import random
import time
from datetime import UTC, datetime

from models.jobs import Outcome, Status
from repository.jobs import JobRepository


def handle_pending_jobs(repository: JobRepository, cutoff: datetime) -> tuple[int, int]:
    success_count = 0
    failed_count = 0

    pending_jobs = repository.list_pending_jobs(cutoff)
    for pending in pending_jobs:
        # Claim the job as running (to handle multiple we need a locking mechanism, ideally DB managed)
        pending.status = Status.RUNNING
        pending.attempts += 1
        pending.updated_at = datetime.now(UTC)
        repository.update(pending)

        # Random outcome for each job, simulate slow work with sleep
        time.sleep(0.5)
        pending.outcome = random.choice([outcome for outcome in Outcome])
        pending.updated_at = datetime.now(UTC)

        if pending.outcome in (Outcome.SUCCESS_200, Outcome.SUCCESS_202):
            pending.status = Status.COMPLETED
            success_count += 1
        else:
            pending.status = Status.FAILED
            failed_count += 1

        repository.update(pending)

    return success_count, failed_count
