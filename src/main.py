from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI
from pydantic import UUID4

from dependencies import get_job_repository
from models.jobs import Job, JobCreate, JobCreateResponse, JobReadResponse
from repository.jobs import JobRepository
from session import create_db_and_tables


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield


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
    print("requested", id)
    job = repository.read(id)
    return job
