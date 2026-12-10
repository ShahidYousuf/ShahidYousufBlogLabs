"""A worker that claims jobs with SKIP LOCKED and sleeps on NOTIFY."""

import argparse
import os
import signal
import threading
import time
import traceback
from datetime import timedelta

import psycopg

from pgqueue import backoff, claim, fail, finish, reap

DSN = os.environ["DATABASE_URL"]
stop = threading.Event()


def send_receipt(conn, job_id, payload, attempts, worker):
    if attempts <= payload.get("fail_first", 0):
        raise ConnectionError("email provider timed out")
    time.sleep(0.05)  # talking to the email provider
    conn.execute(
        "INSERT INTO emails_sent (order_id, worker) VALUES (%s, %s)",
        (payload["order_id"], worker),
    )


HANDLERS = {"send_receipt": send_receipt}


def run_one(conn, worker, args):
    job = claim(conn, worker, timedelta(seconds=args.lease))
    if job is None:
        return False
    job_id, kind, payload, attempts, max_attempts = job
    if args.crash:
        print(f"{worker}: claimed job {job_id}, crashing now")
        os._exit(1)
    try:
        HANDLERS[kind](conn, job_id, payload, attempts, worker)
    except Exception as exc:
        delay = timedelta(seconds=backoff(attempts, base=args.base))
        status = fail(conn, job_id, attempts, repr(exc), delay)
        print(
            f"{worker}: job {job_id} attempt {attempts}/{max_attempts}"
            f" failed ({exc}), now {status}"
        )
        if args.trace:
            traceback.print_exc()
    else:
        if not finish(conn, job_id, attempts):
            print(f"{worker}: lost the lease on job {job_id}")
    return True


def outstanding(conn):
    return conn.execute(
        "SELECT count(*) FROM jobs WHERE status IN ('queued', 'running')"
    ).fetchone()[0]


def next_due(conn, poll):
    """Seconds until the earliest queued job is due, capped at poll."""
    secs = conn.execute(
        "SELECT extract(epoch FROM min(run_at) - now())"
        " FROM jobs WHERE status = 'queued'"
    ).fetchone()[0]
    return poll if secs is None else min(poll, max(float(secs), 0.05))


def wait_for_work(listener, seconds):
    """Sleep until a NOTIFY arrives, the timeout passes, or we stop."""
    deadline = time.monotonic() + seconds
    while not stop.is_set():
        left = deadline - time.monotonic()
        if left <= 0:
            return
        for _ in listener.notifies(timeout=min(1, left), stop_after=1):
            return


def work(worker, args):
    with (
        psycopg.connect(DSN, autocommit=True) as conn,
        psycopg.connect(DSN, autocommit=True) as listener,
    ):
        listener.execute("LISTEN jobs")
        last_reap = 0.0
        while not stop.is_set():
            # Reap on a timer: a busy queue never goes idle.
            if time.monotonic() - last_reap >= args.reap_every:
                for job_id, status in reap(conn):
                    print(f"{worker}: lease expired on job {job_id}, {status}")
                last_reap = time.monotonic()
            if run_one(conn, worker, args):
                continue
            if args.drain and outstanding(conn) == 0:
                return
            wait_for_work(listener, next_due(conn, args.poll))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--lease", type=float, default=30)
    parser.add_argument("--poll", type=float, default=5)
    parser.add_argument("--base", type=float, default=2)
    parser.add_argument("--reap-every", type=float, default=5)
    parser.add_argument("--drain", action="store_true")
    parser.add_argument("--crash", action="store_true")
    parser.add_argument("--trace", action="store_true")
    args = parser.parse_args()

    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    threads = [
        threading.Thread(target=work, args=(f"w{i}", args))
        for i in range(1, args.workers + 1)
    ]
    start = time.monotonic()
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    took = time.monotonic() - start
    print(f"workers: {args.workers}, stopped after {took:.1f}s")


if __name__ == "__main__":
    main()
