from datetime import UTC, datetime
from enum import StrEnum, auto
from typing import Self
from uuid import uuid4

from pydantic import UUID4, BaseModel


class Status(StrEnum):
    PENDING = auto()
    RUNNING = auto()
    COMPLETED = auto()
    FAILED = auto()
    DEAD = auto()


class Job(BaseModel):
    id: UUID4
    status: Status
    url: str
    payload: dict
    outcome: str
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
            outcome="",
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
