"""Place N orders. Each order and its receipt job commit together."""

import os
import sys

import psycopg

from pgqueue import enqueue

count = int(sys.argv[1]) if len(sys.argv) > 1 else 100
customers = ["ayesha", "bilal", "chen", "dana", "emeka", "farah"]

with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
    for i in range(count):
        with conn.transaction():
            order_id = conn.execute(
                "INSERT INTO orders (customer, total)"
                " VALUES (%s, %s) RETURNING id",
                (customers[i % len(customers)], 20 + i % 7 * 5),
            ).fetchone()[0]
            enqueue(conn, "send_receipt", {"order_id": order_id})

print(f"placed {count} orders, queued {count} receipt jobs")
