"""Hold the row lock for the whole job, with or without SKIP LOCKED."""

import os
import sys
import threading
import time

import psycopg

DSN = os.environ["DATABASE_URL"]
SKIP = "--skip-locked" in sys.argv
CLAIM = (
    "SELECT id, payload FROM jobs WHERE status = 'queued'"
    " ORDER BY id LIMIT 1 FOR NO KEY UPDATE"
    + (" SKIP LOCKED" if SKIP else "")
)


def work(name):
    with psycopg.connect(DSN) as conn:
        while True:
            with conn.transaction():
                job = conn.execute(CLAIM).fetchone()
                if job is None:
                    return
                job_id, payload = job
                time.sleep(0.05)  # talking to the email provider
                conn.execute(
                    "INSERT INTO emails_sent (order_id, worker)"
                    " VALUES (%s, %s)",
                    (payload["order_id"], name),
                )
                conn.execute(
                    "UPDATE jobs SET status = 'done' WHERE id = %s",
                    (job_id,),
                )


workers = int(sys.argv[1])
threads = [
    threading.Thread(target=work, args=(f"w{i}",))
    for i in range(1, workers + 1)
]
start = time.monotonic()
for t in threads:
    t.start()
for t in threads:
    t.join()
print(f"{workers} workers done in {time.monotonic() - start:.1f}s")
