import asyncio
import logging
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import UUID4

from models.jobs import Job, JobCreate, JobCreateResponse, JobReadResponse
from repository.jobs import JobRepository
from services.retries import handle_failed_jobs
from services.worker import handle_pending_jobs
from session import SessionDep, create_db_and_tables, get_unmanaged_session

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

logger = logging.getLogger(__name__)


MONITOR_DELAY_SECONDS = 2
WORKER_DELAY_SECONDS = 1


def get_job_repository(session: SessionDep) -> JobRepository:
    return JobRepository(db=session)


def check_failed_jobs():
    with get_unmanaged_session() as session:
        repository = get_job_repository(session)
        retriable, dead = handle_failed_jobs(repository)
        logger.info(f"Scheduled {retriable} jobs for retry")
        if dead:
            logger.warning(f"{dead} jobs flagged as dead")


async def schedule_retries():
    while True:
        try:
            await asyncio.to_thread(check_failed_jobs)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Scheduling retries failed")

        await asyncio.sleep(MONITOR_DELAY_SECONDS)


def check_pending_jobs():
    with get_unmanaged_session() as session:
        repository = get_job_repository(session)
        success, failed = handle_pending_jobs(repository, datetime.now(UTC))
        logger.info(
            f"Worker completed {success + failed} jobs. ({success} success | {failed} failed)"
        )


async def schedule_worker():
    while True:
        try:
            await asyncio.to_thread(check_pending_jobs)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Worker failed")

        await asyncio.sleep(WORKER_DELAY_SECONDS)


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    scheduler_task = asyncio.create_task(schedule_retries())
    worker_task = asyncio.create_task(schedule_worker())
    yield
    scheduler_task.cancel()
    worker_task.cancel()


app = FastAPI(lifespan=lifespan)


RepositoryDep = Annotated[JobRepository, Depends(get_job_repository)]


@app.get("/")
async def root():
    return {"message": "Hello World"}


@app.post("/jobs/", response_model=JobCreateResponse)
def create_job(data: JobCreate, repository: RepositoryDep):
    print("Received", data)
    job = Job.new(data.url, payload=data.payload)
    job = repository.create(job)
    return job


@app.get("/jobs/{id}", response_model=JobReadResponse)
def get_job(id: UUID4, repository: RepositoryDep):
    job = repository.read(id)

    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    return job
