# retry-service
Small internal retry scheduler service that manages job lifecycles:
- Accepts jobs
- Retries failed jobs when eligible
- Stops unrecoverable jobs from being processed further
- Both scheduler and worker function by polling the jobs and picking up work

## Project setup

### Installation

1. Clone the repository with `git clone [URL]`
2. Install dependencies with *uv*: `uv sync` or if using *pip* activate/create a virtual environment and run `pip install .`

### Running

1. *uv*: `uv run -- fastapi dev src/main.py`
2. *pip*: Activate the virtual environment and use `fastapi dev src/main.py`

### Testing

No tests available at this moment. Planned for end to end and unit tests.

## Design

This is a *FastAPI* application that spins up two background tasks at startup, one for the scheduler and one for the worker. These two perform periodic polls of the jobs stored in a *SQLite* database. The worker simulates work and randomizes the result of each job so that the scheduler can act on failed jobs.
This design avoids setting up separate services for a database, workers and even queues. But is does come with tradeoffs such as having to use polling, which introduces some additional delay to carrying out tasks. There is a single worker as the communication channel is the database and this avoids having to control concurrent access to the same rows, but it also means this is not a design that scales.

### Job lifecycle
- Jobs are created with a status of _pending_ which indicates that a worker can pick it up and perform the work
- When a worker picks up a job it changes the status to _running_
- Depending on the outcome of the worker its status may change to either _completed_ or _failed_ and details of the outcome are stored with the job entry
- The retry scheduler periodically looks at all _failed_ jobs to assess their outcome and determine the next step: 
  - If a retry can be attempted then it updates status to _pending_, attempt count and the time for the retry.
  - If it is not a retryable outcome it updates status to _dead_ ensuring no further processing takes place


### Retry rules

When a failed job reaches the retry scheduler two things are checked:
1. The outcome of the job is identified as a retryable one. If it is not the job's status is updated to _dead_ and its lifecycle stops there
2. For retryable outcomes (recorded by the worker based on the response it received, at the moment: 429, 500 and 503):
    - A retry is scheduled if the job attempt count has not reached the maximum number of allowed. This updates the status to _pending_ and an exponential backoff delay is added to the last `next_retry_at` value so the worker does not pick it up too soon
    - Otherwise the job is updated to _dead_

### Avoiding duplicate processing

In the current scenario jobs are only picked up by their status and there are only two consumers: the scheduler and the worker. Each one handles mutually exclusive statuses, so they do not operate on the same jobs at the same time. The worker does claim the job by changing the status to _running_, but this is simply to be explicit about the lifecycle since there is only a single worker. With improvements this step is important for multiple workers as discussed in the next section.

### Multiple worker safety

Since there is only one scheduler and worker the current application has no measures for this. However, there may be multiple stages to how this can be handled.
A first step if using this same model where workers are background tasks and they read from the same SQLite database is to share a lock on the ID of the job they claim.
A future iteration of the services might entail using a database such as *PostgreSQL* and separating the responsibilities of the scheduler and the workers by making them separate services themselves, so each can scale as needed. The lock in this case can be handled by the database on a row level.

### Testing retry logic

There are no tests implemented at the moment.
The plan is to implement both end to end tests and unit tests.
Since the entire job lifecycle is contained in the application an end to end test is possible by overriding the worker to simulate outcomes for the jobs. This allows us to test how the scheduler behaves by polling job rows.
Unit tests were planned for the handling of failed jobs and the enforcing of retry rules. Since everything operates on the *Job* model the resulting Job is a function of the incoming Job state and the configured attempts and outcomes allowed for retries. Some refactoring is still needed for this as the handling of a single *Job* happends inside the body of another function. 

## Improvement opportunities

- The most important: **tests**, which should direct the design and shape of the functions
- Better error handling. In particular for the worker as it can fail and keep the task as _running_ blocking all further processing
- A demo script that launches the service and creates jobs for processing instead of relying on sending manual requests
- I am interested in the multiple worker scenario in the current setup. While I would not favor it for production as is, it appears the worker background tasks do light async work and it might be possible to spawn multiple by relying on application level locks. 
- I believe using queues might improve the overall design to make the job pipeline much clearer and avoid relying on the local database to communicate.