import json
from datetime import datetime

from pydantic import UUID4
from sqlmodel import Field, Session, SQLModel, select

from models.jobs import Job, Status


class JobModel(SQLModel, table=True):
    id: UUID4 = Field(primary_key=True)
    status: Status
    url: str
    payload: str
    outcome: str
    attempts: int
    next_retry_at: datetime
    created_at: datetime
    updated_at: datetime


class JobRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, job: Job) -> Job:
        new = JobModel(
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
        self.db.add(new)
        self.db.commit()
        return job

    def read(self, id: UUID4) -> Job | None:
        stmt = select(JobModel).where(JobModel.id == id)
        result = self.db.exec(stmt).one_or_none()

        if not result:
            return None

        return Job(
            id=result.id,
            status=result.status,
            url=result.url,
            payload=json.loads(result.payload),
            outcome=result.outcome,
            attempts=result.attempts,
            next_retry_at=result.next_retry_at,
            created_at=result.created_at,
            updated_at=result.updated_at,
        )
