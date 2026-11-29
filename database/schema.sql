-- ============================================================================
--  Vehicle Rental Management System - PostgreSQL schema
-- ============================================================================
--  Normalised relational design (3NF) with primary keys, foreign keys,
--  CHECK constraints, UNIQUE constraints and sensible ON DELETE behaviour.
--  Run this file first, then seed.sql.
-- ============================================================================

DROP TABLE IF EXISTS vehicle_locations   CASCADE;
DROP TABLE IF EXISTS maintenance         CASCADE;
DROP TABLE IF EXISTS rental_agreements    CASCADE;
DROP TABLE IF EXISTS payments            CASCADE;
DROP TABLE IF EXISTS bookings            CASCADE;
DROP TABLE IF EXISTS vehicles            CASCADE;
DROP TABLE IF EXISTS vehicle_categories  CASCADE;
DROP TABLE IF EXISTS admins              CASCADE;
DROP TABLE IF EXISTS customers           CASCADE;
DROP TABLE IF EXISTS users               CASCADE;

-- ---------------------------------------------------------------------------
--  users : one row per login account. role drives authorisation.
-- ---------------------------------------------------------------------------
CREATE TABLE users (
    user_id       SERIAL PRIMARY KEY,
    full_name     VARCHAR(120) NOT NULL,
    email         VARCHAR(180) NOT NULL UNIQUE,
    phone         VARCHAR(20),
    password_hash VARCHAR(255) NOT NULL,
    role          VARCHAR(10)  NOT NULL DEFAULT 'customer'
                  CHECK (role IN ('customer', 'admin')),
    created_at    TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ---------------------------------------------------------------------------
--  customers : profile data for accounts with role = 'customer'
-- ---------------------------------------------------------------------------
CREATE TABLE customers (
    customer_id    SERIAL PRIMARY KEY,
    user_id        INTEGER NOT NULL UNIQUE
                   REFERENCES users(user_id) ON DELETE CASCADE,
    address        VARCHAR(255),
    license_number VARCHAR(40),
    date_of_birth  DATE,
    created_at     TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ---------------------------------------------------------------------------
--  admins : profile data for accounts with role = 'admin'
-- ---------------------------------------------------------------------------
CREATE TABLE admins (
    admin_id    SERIAL PRIMARY KEY,
    user_id     INTEGER NOT NULL UNIQUE
                REFERENCES users(user_id) ON DELETE CASCADE,
    designation VARCHAR(80) DEFAULT 'Manager',
    created_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ---------------------------------------------------------------------------
--  vehicle_categories : Hatchback, Sedan, SUV, Bike, Van ...
-- ---------------------------------------------------------------------------
CREATE TABLE vehicle_categories (
    category_id SERIAL PRIMARY KEY,
    name        VARCHAR(60) NOT NULL UNIQUE,
    description VARCHAR(255)
);

-- ---------------------------------------------------------------------------
--  vehicles : the rentable fleet
-- ---------------------------------------------------------------------------
CREATE TABLE vehicles (
    vehicle_id           SERIAL PRIMARY KEY,
    registration_number  VARCHAR(20)  NOT NULL UNIQUE,
    brand                VARCHAR(60)  NOT NULL,
    model                VARCHAR(60)  NOT NULL,
    category_id          INTEGER      NOT NULL
                         REFERENCES vehicle_categories(category_id),
    manufacturing_year   INTEGER      NOT NULL
                         CHECK (manufacturing_year BETWEEN 1990 AND 2100),
    fuel_type            VARCHAR(15)  NOT NULL
                         CHECK (fuel_type IN ('Petrol','Diesel','Electric','Hybrid','CNG')),
    transmission         VARCHAR(12)  NOT NULL
                         CHECK (transmission IN ('Manual','Automatic')),
    seating_capacity     INTEGER      NOT NULL CHECK (seating_capacity BETWEEN 1 AND 60),
    rental_price_per_day NUMERIC(10,2) NOT NULL CHECK (rental_price_per_day >= 0),
    security_deposit     NUMERIC(10,2) NOT NULL DEFAULT 0 CHECK (security_deposit >= 0),
    current_location     VARCHAR(120) NOT NULL DEFAULT 'Main Depot',
    status               VARCHAR(20)  NOT NULL DEFAULT 'Available'
                         CHECK (status IN ('Available','Reserved','Rented','Under Maintenance','Inactive')),
    last_maintenance_date DATE,
    next_maintenance_date DATE,
    created_at           TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_vehicles_category ON vehicles(category_id);
CREATE INDEX idx_vehicles_status   ON vehicles(status);

-- ---------------------------------------------------------------------------
--  bookings : a rental request / contract. Money is stored as a full
--  breakdown so historical bookings are unaffected by later price changes.
-- ---------------------------------------------------------------------------
CREATE TABLE bookings (
    booking_id        SERIAL PRIMARY KEY,
    customer_id       INTEGER NOT NULL REFERENCES customers(customer_id),
    vehicle_id        INTEGER NOT NULL REFERENCES vehicles(vehicle_id),
    pickup_datetime   TIMESTAMP NOT NULL,
    return_datetime   TIMESTAMP NOT NULL,
    rental_days       INTEGER   NOT NULL CHECK (rental_days >= 1),
    daily_rate        NUMERIC(10,2) NOT NULL CHECK (daily_rate >= 0),
    rental_charge     NUMERIC(10,2) NOT NULL CHECK (rental_charge >= 0),
    additional_charges NUMERIC(10,2) NOT NULL DEFAULT 0 CHECK (additional_charges >= 0),
    discount_amount   NUMERIC(10,2) NOT NULL DEFAULT 0 CHECK (discount_amount >= 0),
    tax_amount        NUMERIC(10,2) NOT NULL DEFAULT 0 CHECK (tax_amount >= 0),
    security_deposit  NUMERIC(10,2) NOT NULL DEFAULT 0 CHECK (security_deposit >= 0),
    total_amount      NUMERIC(10,2) NOT NULL CHECK (total_amount >= 0),
    status            VARCHAR(12) NOT NULL DEFAULT 'Pending'
                      CHECK (status IN ('Pending','Approved','Rejected','Active','Completed','Cancelled')),
    created_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_booking_dates CHECK (return_datetime > pickup_datetime)
);

CREATE INDEX idx_bookings_customer ON bookings(customer_id);
CREATE INDEX idx_bookings_vehicle  ON bookings(vehicle_id);
CREATE INDEX idx_bookings_status   ON bookings(status);

-- ---------------------------------------------------------------------------
--  payments : deposits, rental payments and refunds against a booking
-- ---------------------------------------------------------------------------
CREATE TABLE payments (
    payment_id      SERIAL PRIMARY KEY,
    booking_id      INTEGER NOT NULL REFERENCES bookings(booking_id) ON DELETE CASCADE,
    amount          NUMERIC(10,2) NOT NULL CHECK (amount >= 0),
    payment_type    VARCHAR(10) NOT NULL CHECK (payment_type IN ('Deposit','Rental','Refund')),
    method          VARCHAR(20) NOT NULL DEFAULT 'Card'
                    CHECK (method IN ('Card','UPI','NetBanking','Cash','Wallet')),
    status          VARCHAR(10) NOT NULL DEFAULT 'Success'
                    CHECK (status IN ('Success','Pending','Failed')),
    transaction_ref VARCHAR(40) NOT NULL,
    paid_at         TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_payments_booking ON payments(booking_id);

-- ---------------------------------------------------------------------------
--  rental_agreements : one legal agreement per booking
-- ---------------------------------------------------------------------------
CREATE TABLE rental_agreements (
    agreement_id        SERIAL PRIMARY KEY,
    booking_id          INTEGER NOT NULL UNIQUE
                        REFERENCES bookings(booking_id) ON DELETE CASCADE,
    terms               TEXT NOT NULL,
    agreement_date      DATE NOT NULL DEFAULT CURRENT_DATE,
    signed_by_customer  BOOLEAN NOT NULL DEFAULT FALSE,
    odometer_start      INTEGER,
    odometer_end        INTEGER
);

-- ---------------------------------------------------------------------------
--  maintenance : service history + next-due tracking per vehicle
-- ---------------------------------------------------------------------------
CREATE TABLE maintenance (
    maintenance_id   SERIAL PRIMARY KEY,
    vehicle_id       INTEGER NOT NULL REFERENCES vehicles(vehicle_id) ON DELETE CASCADE,
    description      VARCHAR(255) NOT NULL,
    maintenance_date DATE NOT NULL DEFAULT CURRENT_DATE,
    cost             NUMERIC(10,2) NOT NULL DEFAULT 0 CHECK (cost >= 0),
    next_due_date    DATE,
    performed_by     VARCHAR(120),
    created_at       TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_maintenance_vehicle ON maintenance(vehicle_id);

-- ---------------------------------------------------------------------------
--  vehicle_locations : audit trail of where each vehicle has been parked
-- ---------------------------------------------------------------------------
CREATE TABLE vehicle_locations (
    location_id   SERIAL PRIMARY KEY,
    vehicle_id    INTEGER NOT NULL REFERENCES vehicles(vehicle_id) ON DELETE CASCADE,
    location_name VARCHAR(120) NOT NULL,
    note          VARCHAR(255),
    updated_at    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_vehicle_locations_vehicle ON vehicle_locations(vehicle_id);

-- ============================================================================
--  Helper view : bookings joined with the customer + vehicle labels used all
--  over the admin UI. Demonstrates a multi-table JOIN in the schema itself.
-- ============================================================================
CREATE OR REPLACE VIEW v_booking_details AS
SELECT b.booking_id,
       b.status,
       b.pickup_datetime,
       b.return_datetime,
       b.rental_days,
       b.total_amount,
       b.security_deposit,
       b.created_at,
       u.full_name  AS customer_name,
       u.email      AS customer_email,
       c.customer_id,
       v.vehicle_id,
       v.registration_number,
       v.brand || ' ' || v.model AS vehicle_label,
       cat.name     AS category_name
FROM bookings b
JOIN customers c          ON c.customer_id = b.customer_id
JOIN users u              ON u.user_id = c.user_id
JOIN vehicles v           ON v.vehicle_id = b.vehicle_id
JOIN vehicle_categories cat ON cat.category_id = v.category_id;
