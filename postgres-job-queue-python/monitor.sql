SELECT status,
       count(*) AS jobs,
       max(now() - run_at) FILTER (WHERE status = 'queued')
           AS oldest_waiting
FROM jobs
GROUP BY status
ORDER BY status;
