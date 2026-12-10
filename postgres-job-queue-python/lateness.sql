SELECT o.customer, j.attempts,
       round(extract(epoch FROM j.run_at - o.created_at)::numeric, 2)
           AS due_s,
       round(extract(epoch FROM e.sent_at - o.created_at)::numeric, 2)
           AS sent_s
FROM orders o
JOIN jobs j ON (j.payload ->> 'order_id')::int = o.id
LEFT JOIN emails_sent e ON e.order_id = o.id
ORDER BY o.id;
