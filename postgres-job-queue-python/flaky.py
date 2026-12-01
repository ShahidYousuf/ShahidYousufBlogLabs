"""Queue two receipts whose email provider keeps timing out."""

import os

import psycopg

from pgqueue import enqueue

with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
    for customer, fail_first in [("gita", 2), ("hamza", 99)]:
        with conn.transaction():
            order_id = conn.execute(
                "INSERT INTO orders (customer, total)"
                " VALUES (%s, 30) RETURNING id",
                (customer,),
            ).fetchone()[0]
            enqueue(
                conn,
                "send_receipt",
                {"order_id": order_id, "fail_first": fail_first},
            )
print("queued 2 receipts for a flaky email provider")
