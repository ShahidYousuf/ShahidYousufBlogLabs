"""A worker whose lease ran out must not mark the job done."""

import os
from datetime import timedelta

import psycopg

from pgqueue import claim, enqueue, finish, reap

with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as c:
    enqueue(c, "send_receipt", {"order_id": 0})
    slow = claim(c, "slow", timedelta(seconds=-1))  # already expired
    print("reaped:", reap(c))
    fast = claim(c, "fast")
    print("slow finishes:", finish(c, slow[0], slow[3]))
    print("fast finishes:", finish(c, fast[0], fast[3]))
