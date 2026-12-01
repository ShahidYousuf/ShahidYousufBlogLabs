"""The cron-job queue: find a pending job, do it, mark it done."""

import os
import sys
import threading
import time

import psycopg

DSN = os.environ["DATABASE_URL"]


def send_receipt(conn, order_id, worker):
    time.sleep(0.05)  # talking to the email provider
    conn.execute(
        "INSERT INTO emails_sent (order_id, worker) VALUES (%s, %s)",
        (order_id, worker),
    )


def work(name):
    with psycopg.connect(DSN, autocommit=True) as conn:
        while True:
            job = conn.execute(
                "SELECT id, payload FROM jobs WHERE status = 'queued'"
                " ORDER BY id LIMIT 1"
            ).fetchone()
            if job is None:
                return
            job_id, payload = job
            send_receipt(conn, payload["order_id"], name)
            conn.execute(
                "UPDATE jobs SET status = 'done' WHERE id = %s",
                (job_id,),
            )


workers = int(sys.argv[1]) if len(sys.argv) > 1 else 4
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
