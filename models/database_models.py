"""Data-access layer for the Vehicle Rental Management System.

Every function here uses parameterised SQL (``%s`` placeholders) executed
through ``db.py``. Route handlers in ``app.py`` call these and never build SQL
themselves.
"""
import math
import random
import string
from datetime import datetime

from werkzeug.security import generate_password_hash, check_password_hash

from db import query, execute, transaction
from config import Config

# Werkzeug's default (scrypt) is unavailable on some Python builds; pbkdf2 is
# always present and still a sound choice for this project.
_HASH_METHOD = "pbkdf2:sha256"

ACTIVE_BOOKING_STATES = ("Pending", "Approved", "Active")


# ===========================================================================
#  Pricing engine
# ===========================================================================
def compute_pricing(daily_rate, security_deposit, pickup_dt, return_dt,
                    additional_charges=0.0, discount_amount=None):
    """Return a full cost breakdown for a rental.

    Total Rental Cost = rental_days x daily_rate, then discount, tax and any
    optional extras are applied. The security deposit is refundable and shown
    separately from ``total_amount``.
    """
    daily_rate = float(daily_rate)
    security_deposit = float(security_deposit)
    additional_charges = float(additional_charges or 0.0)

    total_hours = (return_dt - pickup_dt).total_seconds() / 3600.0
    rental_days = max(1, int(math.ceil(total_hours / 24.0)))

    rental_charge = round(daily_rate * rental_days, 2)

    if discount_amount is None:
        if rental_days >= Config.LONG_RENTAL_DAYS:
            discount_amount = round(rental_charge * Config.LONG_RENTAL_DISCOUNT, 2)
        else:
            discount_amount = 0.0
    discount_amount = float(discount_amount)

    taxable = rental_charge - discount_amount + additional_charges
    tax_amount = round(taxable * Config.TAX_RATE, 2)
    total_amount = round(taxable + tax_amount, 2)
    payable_now = round(total_amount + security_deposit, 2)

    return {
        "rental_days": rental_days,
        "daily_rate": round(daily_rate, 2),
        "rental_charge": rental_charge,
        "additional_charges": round(additional_charges, 2),
        "discount_amount": discount_amount,
        "tax_rate_pct": round(Config.TAX_RATE * 100, 2),
        "tax_amount": tax_amount,
        "security_deposit": round(security_deposit, 2),
        "total_amount": total_amount,
        "payable_now": payable_now,
    }


def _txn_ref(prefix="TXN"):
    stamp = datetime.now().strftime("%Y%m%d%H%M%S")
    rnd = "".join(random.choices(string.ascii_uppercase + string.digits, k=4))
    return "%s%s%s" % (prefix, stamp, rnd)


# ===========================================================================
#  Users / authentication
# ===========================================================================
def email_exists(email):
    return query("SELECT 1 FROM users WHERE email = %s", (email.lower(),), one=True) is not None


def create_user(full_name, email, phone, password, role="customer",
                address=None, license_number=None, date_of_birth=None,
                designation="Manager"):
    """Create a users row plus the matching customers/admins profile row."""
    pw_hash = generate_password_hash(password, method=_HASH_METHOD)
    with transaction() as cur:
        cur.execute(
            """INSERT INTO users (full_name, email, phone, password_hash, role)
               VALUES (%s, %s, %s, %s, %s) RETURNING user_id""",
            (full_name.strip(), email.lower().strip(), phone, pw_hash, role),
        )
        user_id = cur.fetchone()["user_id"]
        if role == "admin":
            cur.execute(
                "INSERT INTO admins (user_id, designation) VALUES (%s, %s)",
                (user_id, designation),
            )
        else:
            cur.execute(
                """INSERT INTO customers (user_id, address, license_number, date_of_birth)
                   VALUES (%s, %s, %s, %s)""",
                (user_id, address, license_number, date_of_birth or None),
            )
    return user_id


def get_user_by_email(email):
    return query("SELECT * FROM users WHERE email = %s", (email.lower(),), one=True)


def get_user_by_id(user_id):
    return query("SELECT * FROM users WHERE user_id = %s", (user_id,), one=True)


def verify_login(email, password):
    user = get_user_by_email(email)
    if user and check_password_hash(user["password_hash"], password):
        return user
    return None


def get_customer_by_user_id(user_id):
    return query(
        """SELECT c.*, u.full_name, u.email, u.phone
           FROM customers c JOIN users u ON u.user_id = c.user_id
           WHERE c.user_id = %s""",
        (user_id,), one=True,
    )


def get_customer_by_id(customer_id):
    return query(
        """SELECT c.*, u.full_name, u.email, u.phone
           FROM customers c JOIN users u ON u.user_id = c.user_id
           WHERE c.customer_id = %s""",
        (customer_id,), one=True,
    )


def get_admin_by_user_id(user_id):
    return query("SELECT * FROM admins WHERE user_id = %s", (user_id,), one=True)


def update_customer_profile(user_id, full_name, phone, address, license_number, date_of_birth):
    with transaction() as cur:
        cur.execute(
            "UPDATE users SET full_name = %s, phone = %s WHERE user_id = %s",
            (full_name.strip(), phone, user_id),
        )
        cur.execute(
            """UPDATE customers
               SET address = %s, license_number = %s, date_of_birth = %s
               WHERE user_id = %s""",
            (address, license_number, date_of_birth or None, user_id),
        )


def change_password(user_id, new_password):
    execute(
        "UPDATE users SET password_hash = %s WHERE user_id = %s",
        (generate_password_hash(new_password, method=_HASH_METHOD), user_id),
    )


def list_customers():
    return query(
        """SELECT c.customer_id, u.full_name, u.email, u.phone, c.address,
                  c.license_number, u.created_at,
                  COUNT(b.booking_id)                       AS total_bookings,
                  COALESCE(SUM(b.total_amount) FILTER (
                      WHERE b.status IN ('Completed','Active','Approved')), 0) AS lifetime_value
           FROM customers c
           JOIN users u       ON u.user_id = c.user_id
           LEFT JOIN bookings b ON b.customer_id = c.customer_id
           GROUP BY c.customer_id, u.full_name, u.email, u.phone, c.address,
                    c.license_number, u.created_at
           ORDER BY u.created_at DESC"""
    )


# ===========================================================================
#  Categories
# ===========================================================================
def list_categories():
    return query("SELECT * FROM vehicle_categories ORDER BY name")


def list_categories_with_counts():
    return query(
        """SELECT cat.category_id, cat.name, cat.description,
                  COUNT(v.vehicle_id) AS vehicle_count,
                  COUNT(v.vehicle_id) FILTER (WHERE v.status = 'Available') AS available_count
           FROM vehicle_categories cat
           LEFT JOIN vehicles v ON v.category_id = cat.category_id
           GROUP BY cat.category_id, cat.name, cat.description
           ORDER BY cat.name"""
    )


def create_category(name, description):
    return execute(
        "INSERT INTO vehicle_categories (name, description) VALUES (%s, %s) RETURNING category_id",
        (name.strip(), description), returning=True,
    )


def update_category(category_id, name, description):
    execute(
        "UPDATE vehicle_categories SET name = %s, description = %s WHERE category_id = %s",
        (name.strip(), description, category_id),
    )


def delete_category(category_id):
    execute("DELETE FROM vehicle_categories WHERE category_id = %s", (category_id,))


# ===========================================================================
#  Vehicles
# ===========================================================================
_VEHICLE_SELECT = """
    SELECT v.*, cat.name AS category_name
    FROM vehicles v
    JOIN vehicle_categories cat ON cat.category_id = v.category_id
"""


def list_vehicles(category_id=None, max_price=None, fuel_type=None,
                  transmission=None, only_available=False, search=None,
                  status=None, order_by="v.rental_price_per_day"):
    """Filtered vehicle listing. Every filter is optional and parameterised."""
    clauses = []
    params = []
    if category_id:
        clauses.append("v.category_id = %s")
        params.append(category_id)
    if max_price:
        clauses.append("v.rental_price_per_day <= %s")
        params.append(max_price)
    if fuel_type:
        clauses.append("v.fuel_type = %s")
        params.append(fuel_type)
    if transmission:
        clauses.append("v.transmission = %s")
        params.append(transmission)
    if status:
        clauses.append("v.status = %s")
        params.append(status)
    if only_available:
        clauses.append("v.status = 'Available'")
    if search:
        clauses.append("(v.brand ILIKE %s OR v.model ILIKE %s OR v.registration_number ILIKE %s)")
        like = "%" + search.strip() + "%"
        params.extend([like, like, like])

    sql = _VEHICLE_SELECT
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    allowed_order = {
        "v.rental_price_per_day", "v.rental_price_per_day DESC",
        "v.brand", "v.manufacturing_year DESC", "v.seating_capacity DESC",
    }
    if order_by not in allowed_order:
        order_by = "v.rental_price_per_day"
    sql += " ORDER BY " + order_by
    return query(sql, tuple(params))


def get_vehicle(vehicle_id):
    return query(_VEHICLE_SELECT + " WHERE v.vehicle_id = %s", (vehicle_id,), one=True)


def create_vehicle(data):
    return execute(
        """INSERT INTO vehicles
             (registration_number, brand, model, category_id, manufacturing_year,
              fuel_type, transmission, seating_capacity, rental_price_per_day,
              security_deposit, current_location, status,
              last_maintenance_date, next_maintenance_date)
           VALUES (%(registration_number)s, %(brand)s, %(model)s, %(category_id)s,
                   %(manufacturing_year)s, %(fuel_type)s, %(transmission)s,
                   %(seating_capacity)s, %(rental_price_per_day)s, %(security_deposit)s,
                   %(current_location)s, %(status)s, %(last_maintenance_date)s,
                   %(next_maintenance_date)s)
           RETURNING vehicle_id""",
        data, returning=True,
    )


def update_vehicle(vehicle_id, data):
    data = dict(data)
    data["vehicle_id"] = vehicle_id
    execute(
        """UPDATE vehicles SET
             registration_number = %(registration_number)s,
             brand = %(brand)s, model = %(model)s, category_id = %(category_id)s,
             manufacturing_year = %(manufacturing_year)s, fuel_type = %(fuel_type)s,
             transmission = %(transmission)s, seating_capacity = %(seating_capacity)s,
             rental_price_per_day = %(rental_price_per_day)s,
             security_deposit = %(security_deposit)s,
             current_location = %(current_location)s, status = %(status)s,
             last_maintenance_date = %(last_maintenance_date)s,
             next_maintenance_date = %(next_maintenance_date)s
           WHERE vehicle_id = %(vehicle_id)s""",
        data,
    )


def delete_vehicle(vehicle_id):
    """Only allowed when the vehicle has no bookings referencing it."""
    used = query(
        "SELECT 1 FROM bookings WHERE vehicle_id = %s LIMIT 1", (vehicle_id,), one=True
    )
    if used:
        raise ValueError("Cannot delete a vehicle that has booking history. Set it to Inactive instead.")
    execute("DELETE FROM vehicles WHERE vehicle_id = %s", (vehicle_id,))


def set_vehicle_status(vehicle_id, status):
    execute("UPDATE vehicles SET status = %s WHERE vehicle_id = %s", (status, vehicle_id))


def update_vehicle_location(vehicle_id, location_name, note=None):
    with transaction() as cur:
        cur.execute(
            "UPDATE vehicles SET current_location = %s WHERE vehicle_id = %s",
            (location_name, vehicle_id),
        )
        cur.execute(
            "INSERT INTO vehicle_locations (vehicle_id, location_name, note) VALUES (%s, %s, %s)",
            (vehicle_id, location_name, note),
        )


def vehicle_location_history(vehicle_id):
    return query(
        """SELECT location_name, note, updated_at
           FROM vehicle_locations WHERE vehicle_id = %s
           ORDER BY updated_at DESC""",
        (vehicle_id,),
    )


# ===========================================================================
#  Availability + bookings
# ===========================================================================
def is_vehicle_available(vehicle_id, pickup_dt, return_dt, exclude_booking_id=None):
    """True when no active booking for this vehicle overlaps the given window."""
    sql = """
        SELECT 1 FROM bookings
        WHERE vehicle_id = %s
          AND status IN ('Pending', 'Approved', 'Active')
          AND pickup_datetime < %s
          AND return_datetime > %s
    """
    params = [vehicle_id, return_dt, pickup_dt]
    if exclude_booking_id:
        sql += " AND booking_id <> %s"
        params.append(exclude_booking_id)
    sql += " LIMIT 1"
    clash = query(sql, tuple(params), one=True)
    return clash is None


def create_booking(customer_id, vehicle_id, pickup_dt, return_dt,
                   additional_charges=0.0):
    """Create a Pending booking, guarding against double booking.

    The whole thing runs in one transaction: the vehicle row is locked with
    ``SELECT ... FOR UPDATE`` so two concurrent requests cannot both pass the
    overlap check.
    """
    with transaction() as cur:
        cur.execute(
            "SELECT * FROM vehicles WHERE vehicle_id = %s FOR UPDATE", (vehicle_id,)
        )
        vehicle = cur.fetchone()
        if vehicle is None:
            raise ValueError("Vehicle not found.")
        if vehicle["status"] in ("Under Maintenance", "Inactive"):
            raise ValueError("This vehicle is not currently available for rent.")

        cur.execute(
            """SELECT 1 FROM bookings
               WHERE vehicle_id = %s AND status IN ('Pending','Approved','Active')
                 AND pickup_datetime < %s AND return_datetime > %s
               LIMIT 1""",
            (vehicle_id, return_dt, pickup_dt),
        )
        if cur.fetchone():
            raise ValueError("The vehicle is already booked for an overlapping period.")

        pricing = compute_pricing(
            vehicle["rental_price_per_day"], vehicle["security_deposit"],
            pickup_dt, return_dt, additional_charges,
        )

        cur.execute(
            """INSERT INTO bookings
                 (customer_id, vehicle_id, pickup_datetime, return_datetime,
                  rental_days, daily_rate, rental_charge, additional_charges,
                  discount_amount, tax_amount, security_deposit, total_amount, status)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'Pending')
               RETURNING booking_id""",
            (customer_id, vehicle_id, pickup_dt, return_dt,
             pricing["rental_days"], pricing["daily_rate"], pricing["rental_charge"],
             pricing["additional_charges"], pricing["discount_amount"],
             pricing["tax_amount"], pricing["security_deposit"], pricing["total_amount"]),
        )
        booking_id = cur.fetchone()["booking_id"]

        # Reserve the vehicle if it is free right now.
        if vehicle["status"] == "Available":
            cur.execute(
                "UPDATE vehicles SET status = 'Reserved' WHERE vehicle_id = %s",
                (vehicle_id,),
            )

        cur.execute(
            """INSERT INTO rental_agreements (booking_id, terms, signed_by_customer)
               VALUES (%s, %s, FALSE)""",
            (booking_id, _default_agreement_terms()),
        )
    return booking_id, pricing


def _default_agreement_terms():
    return (
        "1. The renter must hold a valid driving licence and be at least 18 years old.\n"
        "2. The vehicle is handed over with a full tank / charge and must be returned the same.\n"
        "3. Fuel, tolls, parking and traffic fines during the rental are the renter's responsibility.\n"
        "4. Late return is charged at 1.5x the daily rate for each extra day.\n"
        "5. Any damage not covered by insurance is deducted from the security deposit.\n"
        "6. The security deposit is refunded within 7 working days of a clean return.\n"
        "7. Cancellation " + str(Config.CANCELLATION_FULL_REFUND_HOURS) +
        "h+ before pickup: full refund. Later: "
        + str(int(Config.CANCELLATION_PARTIAL_REFUND * 100)) + "% refund."
    )


def get_booking(booking_id):
    return query(
        """SELECT b.*, cat.name AS category_name,
                  v.brand, v.model, v.registration_number, v.fuel_type,
                  v.transmission, v.seating_capacity, v.current_location,
                  v.brand || ' ' || v.model AS vehicle_label,
                  u.full_name AS customer_name, u.email AS customer_email,
                  u.phone AS customer_phone, c.address AS customer_address,
                  c.license_number
           FROM bookings b
           JOIN vehicles v            ON v.vehicle_id = b.vehicle_id
           JOIN vehicle_categories cat ON cat.category_id = v.category_id
           JOIN customers c           ON c.customer_id = b.customer_id
           JOIN users u               ON u.user_id = c.user_id
           WHERE b.booking_id = %s""",
        (booking_id,), one=True,
    )


def list_bookings_for_customer(customer_id, status=None):
    sql = """
        SELECT b.*, v.brand || ' ' || v.model AS vehicle_label,
               v.registration_number, cat.name AS category_name,
               COALESCE((SELECT SUM(amount) FROM payments p
                         WHERE p.booking_id = b.booking_id
                           AND p.payment_type IN ('Deposit','Rental')
                           AND p.status = 'Success'), 0)
             - COALESCE((SELECT SUM(amount) FROM payments p
                         WHERE p.booking_id = b.booking_id
                           AND p.payment_type = 'Refund'
                           AND p.status = 'Success'), 0) AS amount_paid
        FROM bookings b
        JOIN vehicles v            ON v.vehicle_id = b.vehicle_id
        JOIN vehicle_categories cat ON cat.category_id = v.category_id
        WHERE b.customer_id = %s
    """
    params = [customer_id]
    if status:
        sql += " AND b.status = %s"
        params.append(status)
    sql += " ORDER BY b.created_at DESC"
    return query(sql, tuple(params))


def list_all_bookings(status=None):
    sql = "SELECT * FROM v_booking_details"
    params = ()
    if status:
        sql += " WHERE status = %s"
        params = (status,)
    sql += " ORDER BY created_at DESC"
    return query(sql, params)


def _sync_vehicle_after_status(cur, booking_id, new_status):
    cur.execute("SELECT vehicle_id FROM bookings WHERE booking_id = %s", (booking_id,))
    row = cur.fetchone()
    if not row:
        return
    vehicle_id = row["vehicle_id"]
    if new_status == "Active":
        cur.execute("UPDATE vehicles SET status = 'Rented' WHERE vehicle_id = %s", (vehicle_id,))
    elif new_status == "Approved":
        cur.execute(
            "UPDATE vehicles SET status = 'Reserved' WHERE vehicle_id = %s AND status = 'Available'",
            (vehicle_id,),
        )
    elif new_status in ("Completed", "Cancelled", "Rejected"):
        # Free the vehicle only if no other live booking needs it.
        cur.execute(
            """SELECT 1 FROM bookings
               WHERE vehicle_id = %s AND booking_id <> %s
                 AND status IN ('Approved', 'Active') LIMIT 1""",
            (vehicle_id, booking_id),
        )
        if not cur.fetchone():
            cur.execute(
                """UPDATE vehicles SET status = 'Available'
                   WHERE vehicle_id = %s AND status IN ('Reserved', 'Rented')""",
                (vehicle_id,),
            )


def set_booking_status(booking_id, new_status):
    valid = {"Pending", "Approved", "Rejected", "Active", "Completed", "Cancelled"}
    if new_status not in valid:
        raise ValueError("Unknown booking status.")
    with transaction() as cur:
        cur.execute(
            "UPDATE bookings SET status = %s WHERE booking_id = %s RETURNING booking_id",
            (new_status, booking_id),
        )
        if cur.fetchone() is None:
            raise ValueError("Booking not found.")
        _sync_vehicle_after_status(cur, booking_id, new_status)


def cancel_booking(booking_id, by_customer_id=None):
    """Cancel a booking and record an automatic refund per the policy."""
    booking = get_booking(booking_id)
    if booking is None:
        raise ValueError("Booking not found.")
    if by_customer_id is not None and booking["customer_id"] != by_customer_id:
        raise PermissionError("You can only cancel your own bookings.")
    if booking["status"] in ("Completed", "Cancelled", "Rejected"):
        raise ValueError("This booking can no longer be cancelled.")

    paid = _net_paid(booking_id)
    hours_to_pickup = (booking["pickup_datetime"] - datetime.now()).total_seconds() / 3600.0
    if hours_to_pickup >= Config.CANCELLATION_FULL_REFUND_HOURS:
        refund = paid
    else:
        refund = round(paid * Config.CANCELLATION_PARTIAL_REFUND, 2)

    with transaction() as cur:
        cur.execute(
            "UPDATE bookings SET status = 'Cancelled' WHERE booking_id = %s", (booking_id,)
        )
        if refund > 0:
            cur.execute(
                """INSERT INTO payments (booking_id, amount, payment_type, method,
                                        status, transaction_ref)
                   VALUES (%s, %s, 'Refund', 'Card', 'Success', %s)""",
                (booking_id, refund, _txn_ref("REF")),
            )
        _sync_vehicle_after_status(cur, booking_id, "Cancelled")
    return refund


# ===========================================================================
#  Payments
# ===========================================================================
def _net_paid(booking_id):
    row = query(
        """SELECT
             COALESCE(SUM(amount) FILTER (
                 WHERE payment_type IN ('Deposit','Rental') AND status = 'Success'), 0)
           - COALESCE(SUM(amount) FILTER (
                 WHERE payment_type = 'Refund' AND status = 'Success'), 0) AS net
           FROM payments WHERE booking_id = %s""",
        (booking_id,), one=True,
    )
    return float(row["net"] or 0)


def record_payment(booking_id, amount, payment_type, method="Card"):
    if payment_type not in ("Deposit", "Rental", "Refund"):
        raise ValueError("Invalid payment type.")
    if float(amount) <= 0:
        raise ValueError("Payment amount must be positive.")
    ref = _txn_ref("REF" if payment_type == "Refund" else "TXN")
    row = execute(
        """INSERT INTO payments (booking_id, amount, payment_type, method, status, transaction_ref)
           VALUES (%s, %s, %s, %s, 'Success', %s) RETURNING payment_id, transaction_ref""",
        (booking_id, amount, payment_type, method, ref), returning=True,
    )
    return row


def booking_payment_summary(booking_id):
    booking = get_booking(booking_id)
    payable = float(booking["total_amount"]) + float(booking["security_deposit"])
    paid = _net_paid(booking_id)
    return {
        "payable_total": round(payable, 2),
        "amount_paid": round(paid, 2),
        "balance_due": round(max(0.0, payable - paid), 2),
    }


def list_payments_for_booking(booking_id):
    return query(
        "SELECT * FROM payments WHERE booking_id = %s ORDER BY paid_at",
        (booking_id,),
    )


def list_payments_for_customer(customer_id):
    return query(
        """SELECT p.*, b.booking_id, v.brand || ' ' || v.model AS vehicle_label
           FROM payments p
           JOIN bookings b ON b.booking_id = p.booking_id
           JOIN vehicles v ON v.vehicle_id = b.vehicle_id
           WHERE b.customer_id = %s
           ORDER BY p.paid_at DESC""",
        (customer_id,),
    )


def list_all_payments(limit=200):
    return query(
        """SELECT p.*, b.booking_id, u.full_name AS customer_name,
                  v.registration_number
           FROM payments p
           JOIN bookings b   ON b.booking_id = p.booking_id
           JOIN customers c  ON c.customer_id = b.customer_id
           JOIN users u      ON u.user_id = c.user_id
           JOIN vehicles v   ON v.vehicle_id = b.vehicle_id
           ORDER BY p.paid_at DESC
           LIMIT %s""",
        (limit,),
    )


# ===========================================================================
#  Rental agreements
# ===========================================================================
def get_agreement(booking_id):
    return query(
        "SELECT * FROM rental_agreements WHERE booking_id = %s", (booking_id,), one=True
    )


def sign_agreement(booking_id, customer_id):
    row = query(
        """SELECT a.agreement_id FROM rental_agreements a
           JOIN bookings b ON b.booking_id = a.booking_id
           WHERE a.booking_id = %s AND b.customer_id = %s""",
        (booking_id, customer_id), one=True,
    )
    if not row:
        raise PermissionError("Agreement not found for this customer.")
    execute(
        "UPDATE rental_agreements SET signed_by_customer = TRUE WHERE booking_id = %s",
        (booking_id,),
    )


def update_agreement(booking_id, terms, odometer_start, odometer_end):
    execute(
        """UPDATE rental_agreements
           SET terms = %s, odometer_start = %s, odometer_end = %s
           WHERE booking_id = %s""",
        (terms, odometer_start or None, odometer_end or None, booking_id),
    )


# ===========================================================================
#  Maintenance
# ===========================================================================
def list_maintenance(vehicle_id=None):
    sql = """
        SELECT m.*, v.registration_number, v.brand || ' ' || v.model AS vehicle_label
        FROM maintenance m
        JOIN vehicles v ON v.vehicle_id = m.vehicle_id
    """
    params = ()
    if vehicle_id:
        sql += " WHERE m.vehicle_id = %s"
        params = (vehicle_id,)
    sql += " ORDER BY m.maintenance_date DESC"
    return query(sql, params)


def add_maintenance(vehicle_id, description, maintenance_date, cost,
                    next_due_date, performed_by, set_under_maintenance=False):
    with transaction() as cur:
        cur.execute(
            """INSERT INTO maintenance
                 (vehicle_id, description, maintenance_date, cost, next_due_date, performed_by)
               VALUES (%s, %s, %s, %s, %s, %s)""",
            (vehicle_id, description, maintenance_date, cost or 0,
             next_due_date or None, performed_by),
        )
        cur.execute(
            """UPDATE vehicles
               SET last_maintenance_date = %s, next_maintenance_date = %s
               WHERE vehicle_id = %s""",
            (maintenance_date, next_due_date or None, vehicle_id),
        )
        if set_under_maintenance:
            cur.execute(
                "UPDATE vehicles SET status = 'Under Maintenance' WHERE vehicle_id = %s",
                (vehicle_id,),
            )


def upcoming_maintenance(days=30):
    return query(
        """SELECT v.vehicle_id, v.registration_number,
                  v.brand || ' ' || v.model AS vehicle_label,
                  v.status, v.next_maintenance_date,
                  (v.next_maintenance_date - CURRENT_DATE) AS days_left
           FROM vehicles v
           WHERE v.next_maintenance_date IS NOT NULL
             AND v.next_maintenance_date <= CURRENT_DATE + %s
           ORDER BY v.next_maintenance_date""",
        (days,),
    )


# ===========================================================================
#  Dashboards & reports
# ===========================================================================
def admin_kpis():
    return query(
        """SELECT
             (SELECT COUNT(*) FROM vehicles)                                    AS total_vehicles,
             (SELECT COUNT(*) FROM vehicles WHERE status = 'Available')         AS available_vehicles,
             (SELECT COUNT(*) FROM vehicles WHERE status = 'Rented')            AS rented_vehicles,
             (SELECT COUNT(*) FROM vehicles WHERE status = 'Reserved')          AS reserved_vehicles,
             (SELECT COUNT(*) FROM vehicles WHERE status = 'Under Maintenance') AS maintenance_vehicles,
             (SELECT COUNT(*) FROM bookings)                                    AS total_bookings,
             (SELECT COUNT(*) FROM bookings WHERE status = 'Active')            AS active_rentals,
             (SELECT COUNT(*) FROM bookings WHERE status = 'Pending')           AS pending_bookings,
             (SELECT COUNT(*) FROM customers)                                   AS total_customers,
             (SELECT COALESCE(SUM(amount), 0) FROM payments
                WHERE payment_type IN ('Deposit','Rental') AND status = 'Success') AS gross_collected,
             (SELECT COALESCE(SUM(amount), 0) FROM payments
                WHERE payment_type = 'Refund' AND status = 'Success')          AS total_refunded
        """,
        one=True,
    )


def admin_recent_bookings(limit=8):
    return query(
        "SELECT * FROM v_booking_details ORDER BY created_at DESC LIMIT %s", (limit,)
    )


def revenue_by_month():
    return query(
        """SELECT TO_CHAR(DATE_TRUNC('month', p.paid_at), 'YYYY-MM') AS month,
                  SUM(amount) FILTER (WHERE payment_type IN ('Deposit','Rental')) AS collected,
                  SUM(amount) FILTER (WHERE payment_type = 'Refund')             AS refunded,
                  COUNT(DISTINCT booking_id)                                     AS bookings_paid
           FROM payments p
           WHERE p.status = 'Success'
           GROUP BY DATE_TRUNC('month', p.paid_at)
           ORDER BY month DESC"""
    )


def bookings_by_category():
    return query(
        """SELECT cat.name AS category,
                  COUNT(b.booking_id)             AS bookings,
                  COALESCE(SUM(b.total_amount), 0) AS revenue,
                  COALESCE(ROUND(AVG(b.rental_days), 1), 0) AS avg_days
           FROM vehicle_categories cat
           LEFT JOIN vehicles v ON v.category_id = cat.category_id
           LEFT JOIN bookings b ON b.vehicle_id = v.vehicle_id
           GROUP BY cat.name
           ORDER BY bookings DESC"""
    )


def top_vehicles(limit=5):
    return query(
        """SELECT v.registration_number, v.brand || ' ' || v.model AS vehicle_label,
                  COUNT(b.booking_id) AS times_booked,
                  COALESCE(SUM(b.total_amount), 0) AS revenue
           FROM vehicles v
           JOIN bookings b ON b.vehicle_id = v.vehicle_id
           WHERE b.status IN ('Completed', 'Active', 'Approved')
           GROUP BY v.vehicle_id, v.registration_number, v.brand, v.model
           HAVING COUNT(b.booking_id) > 0
           ORDER BY times_booked DESC, revenue DESC
           LIMIT %s""",
        (limit,),
    )


def customer_dashboard_data(customer_id):
    stats = query(
        """SELECT
             COUNT(*)                                            AS total_bookings,
             COUNT(*) FILTER (WHERE status = 'Active')           AS active_bookings,
             COUNT(*) FILTER (WHERE status = 'Pending')          AS pending_bookings,
             COALESCE(SUM(total_amount) FILTER (
                 WHERE status IN ('Completed','Active','Approved')), 0) AS total_spent
           FROM bookings WHERE customer_id = %s""",
        (customer_id,), one=True,
    )
    return stats
