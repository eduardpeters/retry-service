from datetime import UTC, datetime, timedelta

from models.jobs import Job, Outcome, Status
from repository.jobs import JobRepository

MAX_ATTEMPTS = 5
BASE_RETRY_DELAY = 1
MAX_RETRY_DELAY = 16


def calculate_next_retry_at(job: Job) -> datetime:
    delay = min(BASE_RETRY_DELAY * 2 ** (job.attempts - 1), MAX_RETRY_DELAY)

    return job.next_retry_at + timedelta(seconds=delay)


def should_flag_as_dead(job: Job) -> bool:
    return job.attempts >= MAX_ATTEMPTS or job.outcome not in (
        Outcome.FAILED_429,
        Outcome.FAILED_500,
        Outcome.FAILED_503,
    )


def handle_failed_jobs(repository: JobRepository) -> tuple[int, int]:
    retry_count = 0
    dead_count = 0

    failed_jobs = repository.list_failed_jobs()
    for failed in failed_jobs:
        # Non-retryable outcomes or exhausted attempts
        if should_flag_as_dead(failed):
            dead_count += 1
            failed.status = Status.DEAD
        else:
            retry_count += 1
            # Schedule a retry
            failed.attempts += 1
            failed.next_retry_at = calculate_next_retry_at(failed)
            failed.status = Status.PENDING

        failed.updated_at = datetime.now(UTC)

        repository.update(failed)

    return retry_count, dead_count
