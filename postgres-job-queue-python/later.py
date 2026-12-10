"""Two receipts that are not due yet: a retry and a delayed job."""

import os
from datetime import timedelta

import psycopg

from pgqueue import enqueue

with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
    for customer, extra, delay in [
        ("kiran", {"fail_first": 1}, 0),
        ("leela", {}, 3),
    ]:
        with conn.transaction():
            order_id = conn.execute(
                "INSERT INTO orders (customer, total)"
                " VALUES (%s, 30) RETURNING id",
                (customer,),
            ).fetchone()[0]
            enqueue(
                conn,
                "send_receipt",
                {"order_id": order_id, **extra},
                timedelta(seconds=delay),
            )
print("queued a receipt that fails once and one due in 3 seconds")
