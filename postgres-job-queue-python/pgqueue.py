"""A job queue in plain PostgreSQL: enqueue, claim, finish, fail."""

import random
from datetime import timedelta

from psycopg.types.json import Jsonb

CLAIM = """
WITH next AS (
    SELECT id
    FROM jobs
    WHERE status = 'queued' AND run_at <= now()
    ORDER BY run_at, id
    LIMIT 1
    FOR NO KEY UPDATE SKIP LOCKED
)
UPDATE jobs
SET status = 'running',
    attempts = jobs.attempts + 1,
    locked_by = %(worker)s,
    locked_until = now() + %(lease)s
FROM next
WHERE jobs.id = next.id
RETURNING jobs.id, jobs.kind, jobs.payload, jobs.attempts,
          jobs.max_attempts
"""

# The attempts check is a fence: if this worker's lease expired and
# someone else claimed the job, attempts has moved on and we change
# nothing.
FINISH = """
UPDATE jobs
SET status = 'done', finished_at = now(),
    locked_by = NULL, locked_until = NULL
WHERE id = %(id)s AND status = 'running' AND attempts = %(attempts)s
"""

FAIL = """
UPDATE jobs
SET status = CASE WHEN attempts >= max_attempts
                  THEN 'dead' ELSE 'queued' END,
    run_at = now() + %(delay)s,
    last_error = %(error)s,
    locked_by = NULL, locked_until = NULL
WHERE id = %(id)s AND status = 'running' AND attempts = %(attempts)s
RETURNING status
"""

# Jobs whose worker vanished: the lease ran out without a finish or
# a fail. Back in the queue they go, or to the dead pile if they
# have used up their attempts.
REAP = """
UPDATE jobs
SET status = CASE WHEN attempts >= max_attempts
                  THEN 'dead' ELSE 'queued' END,
    last_error = 'lease expired',
    locked_by = NULL, locked_until = NULL
WHERE status = 'running' AND locked_until < now()
RETURNING id, status
"""


def enqueue(conn, kind, payload, delay=timedelta(0)):
    """Add a job inside the caller's transaction."""
    row = conn.execute(
        "INSERT INTO jobs (kind, payload, run_at)"
        " VALUES (%s, %s, now() + %s) RETURNING id",
        (kind, Jsonb(payload), delay),
    ).fetchone()
    conn.execute("SELECT pg_notify('jobs', %s)", (kind,))
    return row[0]


def claim(conn, worker, lease=timedelta(seconds=30)):
    return conn.execute(
        CLAIM, {"worker": worker, "lease": lease}
    ).fetchone()


def finish(conn, job_id, attempts):
    cur = conn.execute(FINISH, {"id": job_id, "attempts": attempts})
    return cur.rowcount == 1


def backoff(attempts, base=2.0, cap=300.0):
    """Exponential backoff with full jitter, in seconds."""
    return random.uniform(0, min(cap, base * 2 ** (attempts - 1)))


def fail(conn, job_id, attempts, error, delay):
    row = conn.execute(
        FAIL,
        {
            "id": job_id,
            "attempts": attempts,
            "error": error,
            "delay": delay,
        },
    ).fetchone()
    return row[0] if row else None


def reap(conn):
    return conn.execute(REAP).fetchall()
