# DriveEasy — Vehicle Rental Management System

A web-based platform for renting cars, bikes and commercial vehicles, with a
customer-facing booking flow and an administrative back office. Built as a
college project to demonstrate practical **Python, Flask, SQL (PostgreSQL),
relational database design, CRUD, authentication and web development**.

---

## 1. Features

### Customer
- Register and log in securely (hashed passwords, session-based auth).
- Browse and **filter** vehicles by category, price, fuel type, transmission and availability.
- View full vehicle details.
- Pick rental dates/times, get a **live cost estimate**, and see a full breakdown before confirming.
- Book a vehicle — the system **prevents double booking** for overlapping periods.
- Pay a deposit / rental amount through a **simulated payment** system.
- View current bookings, booking history and payment history.
- View and **sign the rental agreement**.
- **Cancel** a booking; refunds follow the cancellation policy automatically.
- Edit profile and change password.

### Administrator
- Secure admin login with role-based access control.
- **Vehicles:** add, edit, delete, change status, update location (with history).
- **Categories:** create and delete.
- **Bookings:** view all, filter by status, approve / reject / start / complete / cancel.
- **Rental agreements:** edit terms and odometer readings.
- **Maintenance:** record service, track upcoming maintenance, optionally flag a vehicle as *Under Maintenance*.
- **Customers:** view all customers with booking counts and lifetime value.
- **Payments:** see all deposit / rental / refund records.
- **Reports:** revenue by month, performance by category, most-booked vehicles.
- Dashboard KPIs: total / available / rented / maintenance vehicles, bookings, active rentals, revenue.

---

## 2. Technology stack

| Layer | Choice |
|-------|--------|
| Frontend | HTML5, CSS3 (single hand-written stylesheet), vanilla JavaScript |
| Backend | Python 3, Flask |
| Database | PostgreSQL |
| DB driver | `psycopg2` with **parameterised queries** (no ORM, raw SQL) |
| Auth | Flask sessions + Werkzeug password hashing (`pbkdf2:sha256`) + role checks |

---

## 3. Project structure

```
vehicle-rental-system/
├── app.py                  # Flask app: all routes, decorators, validation
├── config.py               # env-driven configuration + business rules
├── db.py                   # psycopg2 connection helper + query/transaction utilities
├── requirements.txt
├── .env.example            # copy to .env and edit
│
├── database/
│   ├── schema.sql          # CREATE TABLE, keys, constraints, indexes, a view
│   ├── seed.sql            # sample data (users, vehicles, bookings, payments...)
│   └── queries.sql         # reference queries: JOIN / GROUP BY / HAVING / subqueries / transactions
│
├── models/
│   └── database_models.py  # data-access layer (every DB call lives here)
│
├── scripts/
│   └── init_db.py          # runs schema.sql then seed.sql
│
├── templates/              # Jinja2 templates (base + public + customer/ + admin/)
└── static/
    ├── css/style.css
    └── js/script.js
```

---

## 4. Database design

Ten normalised tables (3NF) with primary keys, foreign keys and `CHECK`
constraints:

| Table | Purpose | Key relationships |
|-------|---------|-------------------|
| `users` | one login per person; `role` in (`customer`,`admin`) | — |
| `customers` | customer profile | `user_id → users` (1:1) |
| `admins` | admin profile | `user_id → users` (1:1) |
| `vehicle_categories` | Hatchback, Sedan, SUV, Bike, Van, Luxury | — |
| `vehicles` | the fleet; `status` in Available/Reserved/Rented/Under Maintenance/Inactive | `category_id → vehicle_categories` |
| `bookings` | rental contract with full price breakdown | `customer_id → customers`, `vehicle_id → vehicles` |
| `payments` | Deposit / Rental / Refund rows | `booking_id → bookings` |
| `rental_agreements` | one agreement per booking | `booking_id → bookings` (1:1) |
| `maintenance` | service history + next-due tracking | `vehicle_id → vehicles` |
| `vehicle_locations` | audit trail of vehicle locations | `vehicle_id → vehicles` |

Plus a view `v_booking_details` that joins bookings ↔ customers ↔ users ↔
vehicles ↔ categories for the admin lists.

**Referential integrity** is enforced by the foreign keys; profile rows cascade
on user deletion; a vehicle with booking history cannot be hard-deleted (set it
*Inactive* instead).

### SQL concepts demonstrated
`CREATE TABLE`, primary/foreign keys, `CHECK`/`UNIQUE` constraints, `INSERT`,
`SELECT`, `UPDATE`, `DELETE`, multi-table `JOIN`, `GROUP BY` + `HAVING`,
`ORDER BY`, aggregate functions (`COUNT`, `SUM`, `AVG`), scalar and correlated
**subqueries**, date/time operations (`INTERVAL`, `DATE_TRUNC`, `CURRENT_DATE`),
and **transactions** with `SELECT ... FOR UPDATE` row locking for the
double-booking guard. See `database/queries.sql`.

---

## 5. Pricing

```
rental_days   = ceil((return - pickup) / 24h), minimum 1
rental_charge = rental_days × daily_rate
discount      = 10% of rental_charge if rental_days ≥ 7, else 0
tax           = 18% of (rental_charge − discount + add-ons)
total_amount  = rental_charge − discount + add-ons + tax     (rental only)
payable now   = total_amount + refundable security_deposit
```

The estimate is computed live in the browser (`static/js/script.js`) and
authoritatively on the server (`models.compute_pricing`) before a booking is
written.

---

## 6. Setup

### Prerequisites
- Python 3.8+
- PostgreSQL 12+ running locally (or reachable via a URL)

### Step 1 — get the code and a virtual environment
```bash
cd vehicle-rental-system
python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Step 2 — create the database
```bash
createdb vehicle_rental
# or:  psql -U postgres -c "CREATE DATABASE vehicle_rental;"
```

### Step 3 — configure
```bash
cp .env.example .env
# edit .env: set DB_USER / DB_PASSWORD (and DB_HOST/DB_PORT/DB_NAME if not default)
# also set a long random SECRET_KEY
```

### Step 4 — build the schema and load sample data
```bash
python scripts/init_db.py
```
This drops any existing tables, recreates the schema, and inserts sample
vehicles, customers, bookings, payments and maintenance records.

To add the 200 India-wide demo vehicles to an existing database without
resetting it, run `python scripts/add_india_vehicles.py`. Listings include
city, category, fuel, transmission and rental price per day (INR).

### Step 5 — run
```bash
python app.py
```
Open <http://localhost:5001>. (Port 5001 by default because macOS uses 5000 for
AirPlay Receiver; override with `PORT=8000 python app.py`.)

---

## 7. Demo accounts

| Role | Email | Password |
|------|-------|----------|
| Admin | `admin@rental.com` | `Admin@123` |
| Customer | `rahul@example.com` | `Passw0rd!` |
| Customer | `priya@example.com` | `Passw0rd!` |
| Customer | `aman@example.com` | `Passw0rd!` |
| Customer | `sneha@example.com` | `Passw0rd!` |

New customer accounts can be created from the **Sign up** page. Admin accounts
are created directly in the database (by design).

---

## 8. Security

- Passwords hashed with Werkzeug `pbkdf2:sha256` — never stored in plain text.
- Session-based login; `login_required` / `role_required('admin')` decorators
  guard every protected route; customers can only see their own bookings,
  payments and agreements.
- **All** SQL runs through psycopg2 parameter binding (`%s` / `%(name)s`) — no
  string interpolation of user input.
- Server-side validation on every form (email format, password length, date
  ranges, numeric bounds, enum values) plus DB `CHECK` constraints as a second
  line of defence.
- Money-changing operations (booking creation, cancellation/refund, status
  changes) run inside transactions so partial writes cannot occur.

---

## 9. Known limitations / future improvements

- Payments are **simulated** — integrate a real gateway (Razorpay/Stripe) and
  webhooks.
- Add email notifications (booking confirmed, pickup reminder, agreement ready).
- Admin self-service: create/disable admin accounts from the UI with an audit log.
- Vehicle photos upload instead of category emoji.
- Calendar / availability view per vehicle; pricing seasons and coupon codes.
- Pagination and CSV export on the admin tables; charts on the reports page.
- Automated tests (pytest) and CI; Dockerfile + docker-compose for one-command setup.
- Move to SQLAlchemy Core if the query layer grows.

---

## 10. License

Educational project — free to use and modify for learning purposes.
