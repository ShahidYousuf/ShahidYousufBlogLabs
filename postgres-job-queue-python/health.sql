SELECT n_live_tup, n_dead_tup, last_autovacuum
FROM pg_stat_user_tables
WHERE relname = 'jobs';

SELECT pid, state, now() - xact_start AS open_for
FROM pg_stat_activity
WHERE xact_start < now() - interval '10 seconds'  -- minutes in production
ORDER BY xact_start;
