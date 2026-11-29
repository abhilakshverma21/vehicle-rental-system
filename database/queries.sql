-- ============================================================================
--  Reference queries - demonstrate the SQL concepts used by the application.
--  These are illustrative; the app runs the parameterised equivalents from
--  models/database_models.py.
-- ============================================================================

-- 1. JOIN across four tables: every booking with customer + vehicle labels
SELECT b.booking_id, u.full_name AS customer, v.brand || ' ' || v.model AS vehicle,
       b.pickup_datetime, b.return_datetime, b.total_amount, b.status
FROM bookings b
JOIN customers c           ON c.customer_id = b.customer_id
JOIN users u               ON u.user_id = c.user_id
JOIN vehicles v            ON v.vehicle_id = b.vehicle_id
ORDER BY b.created_at DESC;

-- 2. Aggregate + GROUP BY + ORDER BY: fleet size and average price per category
SELECT cat.name AS category,
       COUNT(v.vehicle_id)             AS vehicle_count,
       ROUND(AVG(v.rental_price_per_day), 2) AS avg_daily_price,
       SUM((v.status = 'Available')::int)    AS available_now
FROM vehicle_categories cat
LEFT JOIN vehicles v ON v.category_id = cat.category_id
GROUP BY cat.name
ORDER BY vehicle_count DESC;

-- 3. GROUP BY + HAVING: customers who have spent more than 10,000 in total
SELECT u.full_name,
       COUNT(b.booking_id)   AS bookings,
       SUM(b.total_amount)   AS lifetime_value
FROM users u
JOIN customers c ON c.user_id = u.user_id
JOIN bookings  b ON b.customer_id = c.customer_id
WHERE b.status IN ('Completed', 'Active', 'Approved')
GROUP BY u.full_name
HAVING SUM(b.total_amount) > 10000
ORDER BY lifetime_value DESC;

-- 4. Subquery: vehicles that have never been booked
SELECT v.vehicle_id, v.registration_number, v.brand, v.model
FROM vehicles v
WHERE v.vehicle_id NOT IN (SELECT vehicle_id FROM bookings);

-- 5. Correlated subquery: each vehicle with its most recent maintenance cost
SELECT v.registration_number,
       (SELECT m.cost FROM maintenance m
        WHERE m.vehicle_id = v.vehicle_id
        ORDER BY m.maintenance_date DESC LIMIT 1) AS last_service_cost
FROM vehicles v;

-- 6. Date / time operations: revenue in the last 90 days, by day
SELECT DATE(p.paid_at) AS day,
       SUM(p.amount) FILTER (WHERE p.payment_type IN ('Deposit','Rental')) AS collected,
       SUM(p.amount) FILTER (WHERE p.payment_type = 'Refund')             AS refunded
FROM payments p
WHERE p.paid_at >= CURRENT_DATE - INTERVAL '90 days'
  AND p.status = 'Success'
GROUP BY DATE(p.paid_at)
ORDER BY day;

-- 7. Overlap check used to PREVENT DOUBLE BOOKING for a given vehicle/date range
--    (:vehicle_id, :pickup, :return are bound parameters in the app)
SELECT b.booking_id
FROM bookings b
WHERE b.vehicle_id = :vehicle_id
  AND b.status IN ('Pending', 'Approved', 'Active')
  AND b.pickup_datetime < :return
  AND b.return_datetime > :pickup;

-- 8. Transaction: confirm a booking and reserve the vehicle atomically
BEGIN;
    UPDATE vehicles SET status = 'Reserved'
    WHERE vehicle_id = :vehicle_id AND status = 'Available';

    INSERT INTO bookings (customer_id, vehicle_id, pickup_datetime, return_datetime,
                          rental_days, daily_rate, rental_charge, discount_amount,
                          tax_amount, security_deposit, total_amount, status)
    VALUES (:customer_id, :vehicle_id, :pickup, :return, :days, :rate, :charge,
            :discount, :tax, :deposit, :total, 'Pending');
COMMIT;

-- 9. UPDATE + DELETE examples
UPDATE vehicles SET status = 'Available', current_location = 'Delhi Depot'
WHERE vehicle_id = 7;

DELETE FROM vehicle_locations
WHERE updated_at < CURRENT_DATE - INTERVAL '1 year';

-- 10. Admin dashboard KPIs in a single pass
SELECT
  (SELECT COUNT(*) FROM vehicles)                                   AS total_vehicles,
  (SELECT COUNT(*) FROM vehicles WHERE status = 'Available')        AS available,
  (SELECT COUNT(*) FROM vehicles WHERE status = 'Rented')           AS rented,
  (SELECT COUNT(*) FROM vehicles WHERE status = 'Under Maintenance') AS in_maintenance,
  (SELECT COUNT(*) FROM bookings)                                   AS total_bookings,
  (SELECT COUNT(*) FROM bookings WHERE status = 'Active')           AS active_rentals,
  (SELECT COALESCE(SUM(amount),0) FROM payments
     WHERE payment_type IN ('Deposit','Rental') AND status = 'Success') AS gross_revenue;
