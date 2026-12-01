-- Finished jobs are history, not queue. Keep a week of it.
DELETE FROM jobs
WHERE status = 'done' AND finished_at < now() - interval '7 days';
