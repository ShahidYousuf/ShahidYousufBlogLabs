SELECT count(DISTINCT order_id) AS orders_emailed,
       count(*) AS emails_sent,
       count(*) - count(DISTINCT order_id) AS duplicates
FROM emails_sent;
