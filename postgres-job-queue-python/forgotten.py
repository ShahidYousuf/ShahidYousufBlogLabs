"""A one-off data fix that never got its commit."""

import os
import time

import psycopg

conn = psycopg.connect(os.environ["DATABASE_URL"])  # not autocommit
conn.execute("UPDATE orders SET customer = 'ayesha' WHERE id = 1")
print("fixed a typo, back after lunch")
time.sleep(600)  # no commit: the transaction stays open
