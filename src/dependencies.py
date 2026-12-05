from repository.jobs import JobRepository
from session import SessionDep


def get_job_repository(session: SessionDep) -> JobRepository:
    return JobRepository(db=session)
