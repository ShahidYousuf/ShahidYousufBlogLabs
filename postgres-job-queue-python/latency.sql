SELECT o.customer,
       round(extract(epoch FROM e.sent_at - o.created_at)::numeric, 2)
           AS seconds_to_receipt
FROM orders o
JOIN emails_sent e ON e.order_id = o.id;
