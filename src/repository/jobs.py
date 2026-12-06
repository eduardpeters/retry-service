import json
from datetime import datetime
from typing import Self

from pydantic import UUID4
from sqlmodel import Field, Session, SQLModel, select, update

from models.jobs import Job, Outcome, Status


class JobNotFound(Exception):
    pass


class JobModel(SQLModel, table=True):
    id: UUID4 = Field(primary_key=True)
    status: Status
    url: str
    payload: str
    outcome: Outcome
    attempts: int
    next_retry_at: datetime
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_job(cls, job: Job) -> Self:
        return cls(
            id=job.id,
            status=job.status,
            url=job.url,
            payload=json.dumps(job.payload),
            outcome=job.outcome,
            attempts=job.attempts,
            next_retry_at=job.next_retry_at,
            created_at=job.created_at,
            updated_at=job.updated_at,
        )

    def to_job(self) -> Job:
        return Job(
            id=self.id,
            status=self.status,
            url=self.url,
            payload=json.loads(self.payload),
            outcome=self.outcome,
            attempts=self.attempts,
            next_retry_at=self.next_retry_at,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )


class JobRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, job: Job) -> Job:
        new = JobModel.from_job(job)
        self.db.add(new)
        self.db.commit()
        return job

    def _read_row(self, id: UUID4) -> JobModel | None:
        stmt = select(JobModel).where(JobModel.id == id)
        return self.db.exec(stmt).one_or_none()

    def read(self, id: UUID4) -> Job | None:
        result = self._read_row(id)

        if not result:
            return None

        return result.to_job()

    def update(self, job: Job) -> Job:
        row = self._read_row(job.id)
        if not row:
            raise JobNotFound

        row.sqlmodel_update(JobModel.from_job(job).model_dump())
        self.db.add(row)
        self.db.commit()
        return job

    def list_failed_jobs(self) -> list[Job]:
        stmt = select(JobModel).where(
            JobModel.status == Status.FAILED,
        )
        results = self.db.exec(stmt).all()

        return [result.to_job() for result in results]

    def list_pending_jobs(self, cutoff: datetime) -> list[Job]:
        stmt = select(JobModel).where(
            JobModel.status == Status.PENDING, JobModel.next_retry_at <= cutoff
        )
        results = self.db.exec(stmt).all()

        return [result.to_job() for result in results]
