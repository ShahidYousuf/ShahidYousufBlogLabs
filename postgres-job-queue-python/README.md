# Build a Postgres job queue in Python

The lab for [How to Build a Job Queue in Postgres and Python](https://shahidyousuf.dev/blog/postgres-job-queue-python/). It runs PostgreSQL and a Python app container for a small bakery that emails a receipt for every order, starting with a cron-style worker that sends each receipt four times and ending with a queue that uses `FOR NO KEY UPDATE SKIP LOCKED`, leases, retries with backoff, dead jobs and `LISTEN`/`NOTIFY`.

The article explains each step and what its output means. This folder is the code.

Tested with PostgreSQL 18.7, Python 3.14.10 and psycopg 3.3.9.

## Run it

You need Docker with Docker Compose.

```bash
docker compose up -d --wait db
docker compose build app
docker compose run --rm app python seed.py 200
```

Then follow the article from Step 2. `reset.sql` empties the tables between steps:

```bash
docker compose exec -T db psql -U app -d shop -f - < reset.sql
```

## Files by step

| Step | Files |
|---|---|
| 1. Set up the bakery lab | `docker-compose.yml`, `Dockerfile`, `requirements.txt`, `schema.sql`, `seed.py`, `reset.sql` |
| 2. Send every receipt four times | `naive.py`, `report.sql` |
| 3. Lock the row, then skip locked rows | `locked.py` |
| 4. Claim with a lease | `pgqueue.py`, `worker.py` |
| 5. Crash a worker mid-job | `worker.py --crash`, `check_fence.py` |
| 6. Retry a flaky email provider | `flaky.py` |
| 7. Enqueue with the order, wake with NOTIFY, wake on time for retries and delayed jobs | `checkout.py`, `latency.sql`, `later.py`, `lateness.sql` |
| 8. Keep the jobs table healthy | `forgotten.py`, `health.sql`, `monitor.sql`, `cleanup.sql` |

## Clean up

```bash
docker compose down -v
```

Everything here is throwaway: dev-only credentials and fake orders. `emails_sent` stands in for an email provider; nothing is ever sent.
