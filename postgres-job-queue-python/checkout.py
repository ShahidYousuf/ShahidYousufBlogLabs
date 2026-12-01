"""One order that fails at checkout, and one that succeeds."""

import os

import psycopg

from pgqueue import enqueue


def place_order(conn, customer, total):
    with conn.transaction():
        order_id = conn.execute(
            "INSERT INTO orders (customer, total)"
            " VALUES (%s, %s) RETURNING id",
            (customer, total),
        ).fetchone()[0]
        enqueue(conn, "send_receipt", {"order_id": order_id})
        if total <= 0:
            raise ValueError("payment declined")
    return order_id


with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
    try:
        place_order(conn, "ivan", 0)
    except ValueError as exc:
        print(f"ivan's order rolled back: {exc}")
    print(f"jaya's order {place_order(conn, 'jaya', 45)} committed")
