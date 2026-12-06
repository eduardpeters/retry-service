from datetime import UTC, datetime
from enum import IntEnum, StrEnum, auto
from typing import Self
from uuid import uuid4

from pydantic import UUID4, BaseModel


class Status(StrEnum):
    PENDING = auto()
    RUNNING = auto()
    COMPLETED = auto()
    FAILED = auto()
    DEAD = auto()


class Outcome(IntEnum):
    PENDING = 0
    SUCCESS_200 = 200
    SUCCESS_202 = 202
    FAILED_429 = 429
    FAILED_500 = 500
    FAILED_503 = 503
    FAILED_OTHER = 599


class Job(BaseModel):
    id: UUID4
    status: Status
    url: str
    payload: dict
    outcome: Outcome
    attempts: int
    next_retry_at: datetime
    created_at: datetime
    updated_at: datetime

    @classmethod
    def new(cls, url: str, payload: dict) -> Self:
        now = datetime.now(UTC)
        return cls(
            id=uuid4(),
            status=Status.PENDING,
            url=url,
            payload=payload,
            outcome=Outcome.PENDING,
            attempts=0,
            next_retry_at=now,
            created_at=now,
            updated_at=now,
        )


class JobCreate(BaseModel):
    url: str
    payload: dict


class JobCreateResponse(BaseModel):
    id: UUID4
    status: Status


class JobReadResponse(BaseModel):
    id: UUID4
    status: Status
    attempts: int
    next_retry_at: datetime
