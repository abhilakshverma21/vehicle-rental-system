-- ============================================================================
--  Sample data for the Vehicle Rental Management System
--  Run AFTER schema.sql.  Passwords (for the demo accounts):
--      admin@rental.com      ->  Admin@123
--      any customer@*        ->  Passw0rd!
--  Hashes below are Werkzeug pbkdf2:sha256 hashes of those passwords.
-- ============================================================================

-- ------------------------------------------------------------------ users ---
INSERT INTO users (full_name, email, phone, password_hash, role) VALUES
 ('Site Administrator', 'admin@rental.com',   '9800000000',
  'pbkdf2:sha256:1000000$twL8Bjj5HG8KgQp8$2ee493f6d63ff74e0110944ee7b608745f2eb1fcd67c6a281a1cece015d2d4bc', 'admin'),
 ('Rahul Sharma',       'rahul@example.com',  '9811111111',
  'pbkdf2:sha256:1000000$HsDedotnGNk1Ywus$d473414f1fde64f4cf36b4d9941fdfb68122fdca45c35c4ac55ecf679a3fd6c4', 'customer'),
 ('Priya Nair',         'priya@example.com',  '9822222222',
  'pbkdf2:sha256:1000000$HsDedotnGNk1Ywus$d473414f1fde64f4cf36b4d9941fdfb68122fdca45c35c4ac55ecf679a3fd6c4', 'customer'),
 ('Aman Verma',         'aman@example.com',   '9833333333',
  'pbkdf2:sha256:1000000$HsDedotnGNk1Ywus$d473414f1fde64f4cf36b4d9941fdfb68122fdca45c35c4ac55ecf679a3fd6c4', 'customer'),
 ('Sneha Iyer',         'sneha@example.com',  '9844444444',
  'pbkdf2:sha256:1000000$HsDedotnGNk1Ywus$d473414f1fde64f4cf36b4d9941fdfb68122fdca45c35c4ac55ecf679a3fd6c4', 'customer');

INSERT INTO admins (user_id, designation)
SELECT user_id, 'Fleet Manager' FROM users WHERE email = 'admin@rental.com';

INSERT INTO customers (user_id, address, license_number, date_of_birth)
SELECT user_id, addr, lic, dob FROM (VALUES
 ('rahul@example.com', 'A-12 Green Park, New Delhi',      'DL-0420110149646', DATE '1994-04-12'),
 ('priya@example.com', '7 Marine Drive, Mumbai',          'MH-0120100234567', DATE '1996-08-25'),
 ('aman@example.com',  '221B Sector 17, Chandigarh',      'CH-0320120456789', DATE '1992-01-30'),
 ('sneha@example.com', '54 MG Road, Bengaluru',           'KA-0520150987654', DATE '1998-11-05')
) AS s(email, addr, lic, dob)
JOIN users u ON u.email = s.email;

-- ------------------------------------------------------ vehicle_categories ---
INSERT INTO vehicle_categories (name, description) VALUES
 ('Hatchback',  'Compact city cars, 4-5 seats'),
 ('Sedan',      'Mid-size comfort cars, 5 seats'),
 ('SUV',        'Sport utility vehicles, 5-7 seats'),
 ('Bike',       'Two-wheelers and scooters'),
 ('Van',        'People / cargo movers, 7-12 seats'),
 ('Luxury',     'Premium and executive vehicles');

-- --------------------------------------------------------------- vehicles ---
INSERT INTO vehicles
 (registration_number, brand, model, category_id, manufacturing_year, fuel_type,
  transmission, seating_capacity, rental_price_per_day, security_deposit,
  current_location, status, last_maintenance_date, next_maintenance_date)
SELECT v.reg, v.brand, v.model, c.category_id, v.yr, v.fuel, v.trans, v.seats,
       v.price, v.dep, v.loc, v.status, v.lastm, v.nextm
FROM (VALUES
 ('DL01AB1234','Maruti Suzuki','Swift',      'Hatchback', 2022,'Petrol','Manual',    5, 1800.00, 5000.00, 'Delhi Depot',     'Available',        DATE '2026-06-01', DATE '2026-12-01'),
 ('DL02CD5678','Hyundai','i20',              'Hatchback', 2021,'Petrol','Automatic',  5, 2100.00, 6000.00, 'Delhi Depot',     'Available',        DATE '2026-05-15', DATE '2026-11-15'),
 ('MH03EF9012','Honda','City',               'Sedan',     2023,'Petrol','Automatic',  5, 2800.00, 8000.00, 'Mumbai Depot',    'Available',        DATE '2026-07-10', DATE '2027-01-10'),
 ('MH04GH3456','Skoda','Slavia',             'Sedan',     2022,'Diesel','Manual',     5, 3000.00, 8000.00, 'Mumbai Depot',    'Rented',          DATE '2026-04-20', DATE '2026-10-20'),
 ('KA05IJ7890','Toyota','Fortuner',          'SUV',       2023,'Diesel','Automatic',  7, 6500.00,20000.00, 'Bengaluru Depot', 'Available',        DATE '2026-08-01', DATE '2027-02-01'),
 ('KA06KL1234','Mahindra','Thar',            'SUV',       2022,'Diesel','Manual',     4, 4500.00,15000.00, 'Bengaluru Depot', 'Available',        DATE '2026-03-12', DATE '2026-09-12'),
 ('KA07MN5678','Kia','Seltos',               'SUV',       2021,'Petrol','Automatic',  5, 3800.00,12000.00, 'Bengaluru Depot', 'Under Maintenance',DATE '2026-09-02', DATE '2026-09-16'),
 ('CH08OP9012','Royal Enfield','Classic 350','Bike',      2023,'Petrol','Manual',     2,  700.00, 3000.00, 'Chandigarh Depot','Available',        DATE '2026-06-25', DATE '2026-12-25'),
 ('CH09QR3456','Honda','Activa 6G',          'Bike',      2022,'Petrol','Automatic',  2,  400.00, 1500.00, 'Chandigarh Depot','Available',        DATE '2026-07-01', DATE '2027-01-01'),
 ('DL10ST7890','Maruti Suzuki','Ertiga',     'Van',       2021,'CNG','Manual',        7, 3200.00, 9000.00, 'Delhi Depot',     'Available',        DATE '2026-05-05', DATE '2026-11-05'),
 ('DL11UV1234','Force','Traveller',          'Van',       2020,'Diesel','Manual',    12, 5000.00,15000.00, 'Delhi Depot',     'Reserved',        DATE '2026-04-01', DATE '2026-10-01'),
 ('MH12WX5678','BMW','3 Series',             'Luxury',    2023,'Petrol','Automatic',  5, 9000.00,40000.00, 'Mumbai Depot',    'Available',        DATE '2026-08-20', DATE '2027-02-20'),
 ('MH13YZ9012','Mercedes-Benz','E-Class',    'Luxury',    2022,'Diesel','Automatic',  5,11000.00,50000.00, 'Mumbai Depot',    'Available',        DATE '2026-07-18', DATE '2027-01-18'),
 ('KA14AB3456','Tata','Nexon EV',            'SUV',       2023,'Electric','Automatic', 5, 3500.00,12000.00, 'Bengaluru Depot', 'Inactive',        DATE '2026-02-10', DATE '2026-08-10')
) AS v(reg, brand, model, cat, yr, fuel, trans, seats, price, dep, loc, status, lastm, nextm)
JOIN vehicle_categories c ON c.name = v.cat;

-- --------------------------------------------------------------- bookings ---
-- One completed (past), one active (in progress), one pending approval.
INSERT INTO bookings
 (customer_id, vehicle_id, pickup_datetime, return_datetime, rental_days, daily_rate,
  rental_charge, additional_charges, discount_amount, tax_amount, security_deposit,
  total_amount, status, created_at)
SELECT cu.customer_id, ve.vehicle_id, b.pick, b.ret, b.days, b.rate,
       b.charge, 0, b.disc, b.tax, b.dep, b.total, b.status, b.created
FROM (VALUES
 ('rahul@example.com','MH04GH3456',
   TIMESTAMP '2026-09-05 10:00', TIMESTAMP '2026-09-12 10:00', 7, 3000.00,
   21000.00, 2100.00, 3402.00, 8000.00, 26302.00, 'Active',   TIMESTAMP '2026-09-01 09:15'),
 ('priya@example.com','DL01AB1234',
   TIMESTAMP '2026-07-01 09:00', TIMESTAMP '2026-07-04 09:00', 3, 1800.00,
   5400.00, 0.00, 972.00, 5000.00, 6372.00, 'Completed', TIMESTAMP '2026-06-28 18:40'),
 ('aman@example.com','DL11UV1234',
   TIMESTAMP '2026-09-20 07:00', TIMESTAMP '2026-09-23 20:00', 4, 5000.00,
   20000.00, 0.00, 3600.00, 15000.00, 23600.00, 'Pending', TIMESTAMP '2026-09-08 12:05')
) AS b(email, reg, pick, ret, days, rate, charge, disc, tax, dep, total, status, created)
JOIN users u  ON u.email = b.email
JOIN customers cu ON cu.user_id = u.user_id
JOIN vehicles ve  ON ve.registration_number = b.reg;

-- --------------------------------------------------------------- payments ---
INSERT INTO payments (booking_id, amount, payment_type, method, status, transaction_ref, paid_at)
SELECT bk.booking_id, p.amount, p.ptype, p.method, 'Success', p.ref, p.paid
FROM (VALUES
 ('MH04GH3456', 'Active',    8000.00,  'Deposit', 'Card', 'TXN20260901A1', TIMESTAMP '2026-09-01 09:16'),
 ('MH04GH3456', 'Active',   18302.00,  'Rental',  'UPI',  'TXN20260901A2', TIMESTAMP '2026-09-01 09:17'),
 ('DL01AB1234', 'Completed', 5000.00,  'Deposit', 'Card', 'TXN20260628P1', TIMESTAMP '2026-06-28 18:41'),
 ('DL01AB1234', 'Completed', 6372.00,  'Rental',  'Card', 'TXN20260628P2', TIMESTAMP '2026-06-28 18:42'),
 ('DL01AB1234', 'Completed', 5000.00,  'Refund',  'Card', 'TXN20260704P3', TIMESTAMP '2026-07-04 11:00')
) AS p(reg, bstatus, amount, ptype, method, ref, paid)
JOIN vehicles ve ON ve.registration_number = p.reg
JOIN bookings bk ON bk.vehicle_id = ve.vehicle_id AND bk.status = p.bstatus;

-- ------------------------------------------------------ rental_agreements ---
INSERT INTO rental_agreements (booking_id, terms, agreement_date, signed_by_customer, odometer_start)
SELECT bk.booking_id,
       'The renter agrees to return the vehicle in the same condition, bear fuel costs, ' ||
       'traffic fines and any damage not covered by the security deposit. Late return is ' ||
       'charged at 1.5x the daily rate per extra day.',
       bk.created_at::date, TRUE, 41250
FROM bookings bk JOIN vehicles ve ON ve.vehicle_id = bk.vehicle_id
WHERE ve.registration_number = 'MH04GH3456' AND bk.status = 'Active';

-- ------------------------------------------------------------ maintenance ---
INSERT INTO maintenance (vehicle_id, description, maintenance_date, cost, next_due_date, performed_by)
SELECT ve.vehicle_id, m.descr, m.mdate, m.cost, m.due, m.by
FROM (VALUES
 ('KA07MN5678', 'Clutch replacement and general service', DATE '2026-09-02', 14500.00, DATE '2026-09-16', 'CarCare Bengaluru'),
 ('DL01AB1234', 'Oil change, brake pad inspection',        DATE '2026-06-01',  3200.00, DATE '2026-12-01', 'Delhi Depot Workshop'),
 ('KA14AB3456', 'Battery health check (EV)',               DATE '2026-02-10',  1800.00, DATE '2026-08-10', 'Tata Authorised Service')
) AS m(reg, descr, mdate, cost, due, by)
JOIN vehicles ve ON ve.registration_number = m.reg;

-- ------------------------------------------------------- vehicle_locations ---
INSERT INTO vehicle_locations (vehicle_id, location_name, note)
SELECT ve.vehicle_id, l.loc, l.note
FROM (VALUES
 ('MH04GH3456', 'Mumbai Depot',    'Handed to customer for active booking'),
 ('KA07MN5678', 'CarCare Bengaluru','Sent for clutch work'),
 ('DL11UV1234', 'Delhi Depot',     'Held for upcoming reservation')
) AS l(reg, loc, note)
JOIN vehicles ve ON ve.registration_number = l.reg;
