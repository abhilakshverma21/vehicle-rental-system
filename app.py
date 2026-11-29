"""Vehicle Rental Management System - Flask application entry point.

Run with:  python app.py   (after setting up the database - see README.md)
"""
import functools
import os
import re
from datetime import datetime, timedelta

from flask import (Flask, render_template, request, redirect, url_for, session,
                   flash, abort)

from config import Config
from db import close_connection
import models.database_models as m

app = Flask(__name__)
app.config.from_object(Config)
app.secret_key = Config.SECRET_KEY
app.teardown_appcontext(close_connection)

FUEL_TYPES = ["Petrol", "Diesel", "Electric", "Hybrid", "CNG"]
TRANSMISSIONS = ["Manual", "Automatic"]
VEHICLE_STATUSES = ["Available", "Reserved", "Rented", "Under Maintenance", "Inactive"]
PAYMENT_METHODS = ["Card", "UPI", "NetBanking", "Cash", "Wallet"]


# ===========================================================================
#  Auth helpers
# ===========================================================================
@app.context_processor
def inject_user():
    return {"current_user": session.get("user"), "now": datetime.now()}


def login_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if "user" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def role_required(role):
    def decorator(view):
        @functools.wraps(view)
        def wrapped(*args, **kwargs):
            user = session.get("user")
            if not user:
                flash("Please log in to continue.", "warning")
                return redirect(url_for("login", next=request.path))
            if user["role"] != role:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator


customer_required = role_required("customer")
admin_required = role_required("admin")


def current_customer_id():
    cust = m.get_customer_by_user_id(session["user"]["id"])
    return cust["customer_id"] if cust else None


# ===========================================================================
#  Small parsing / validation helpers
# ===========================================================================
def parse_dt(value):
    if not value:
        return None
    for fmt in ("%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    return None


def parse_date(value):
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


def to_float(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def to_int(value, default=None):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# ===========================================================================
#  Public pages
# ===========================================================================
@app.route("/")
def index():
    vehicles = m.list_vehicles(only_available=True)[:6]
    categories = m.list_categories_with_counts()
    return render_template("index.html", vehicles=vehicles, categories=categories)


@app.route("/about")
def about():
    return render_template("about.html")


# ===========================================================================
#  Registration / login / logout
# ===========================================================================
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        f = request.form
        full_name = (f.get("full_name") or "").strip()
        email = (f.get("email") or "").strip().lower()
        phone = (f.get("phone") or "").strip()
        password = f.get("password") or ""
        confirm = f.get("confirm_password") or ""
        address = (f.get("address") or "").strip()
        license_number = (f.get("license_number") or "").strip()
        dob = parse_date(f.get("date_of_birth"))

        errors = []
        if len(full_name) < 3:
            errors.append("Please enter your full name.")
        if not EMAIL_RE.match(email):
            errors.append("Please enter a valid email address.")
        if phone and not re.match(r"^[0-9+\-\s]{7,15}$", phone):
            errors.append("Phone number looks invalid.")
        if len(password) < 8:
            errors.append("Password must be at least 8 characters.")
        if password != confirm:
            errors.append("Passwords do not match.")
        if email and m.email_exists(email):
            errors.append("An account with that email already exists.")

        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("register.html", form=f)

        m.create_user(full_name, email, phone, password, role="customer",
                      address=address, license_number=license_number,
                      date_of_birth=dob)
        flash("Account created. You can now log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html", form={})


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        user = m.verify_login(email, password)
        if not user:
            flash("Invalid email or password.", "danger")
            return render_template("login.html", email=email)
        session.clear()
        session["user"] = {
            "id": user["user_id"],
            "name": user["full_name"],
            "email": user["email"],
            "role": user["role"],
        }
        flash("Welcome back, %s!" % user["full_name"], "success")
        nxt = request.args.get("next")
        if nxt and nxt.startswith("/"):
            return redirect(nxt)
        return redirect(url_for("admin_dashboard" if user["role"] == "admin" else "dashboard"))

    return render_template("login.html", email="")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


# ===========================================================================
#  Vehicle browsing
# ===========================================================================
@app.route("/vehicles")
def vehicles():
    category_id = to_int(request.args.get("category"))
    max_price = to_float(request.args.get("max_price"), default=None) if request.args.get("max_price") else None
    fuel_type = request.args.get("fuel_type") or None
    transmission = request.args.get("transmission") or None
    only_available = request.args.get("available") == "1"
    search = request.args.get("q") or None
    sort = request.args.get("sort") or "v.rental_price_per_day"

    results = m.list_vehicles(
        category_id=category_id, max_price=max_price, fuel_type=fuel_type,
        transmission=transmission, only_available=only_available, search=search,
        order_by=sort,
    )
    return render_template(
        "vehicles.html", vehicles=results, categories=m.list_categories(),
        fuel_types=FUEL_TYPES, transmissions=TRANSMISSIONS, filters=request.args,
    )


@app.route("/vehicles/<int:vehicle_id>")
def vehicle_details(vehicle_id):
    vehicle = m.get_vehicle(vehicle_id)
    if not vehicle:
        abort(404)
    # default suggested window: tomorrow 10:00 -> +3 days
    start = (datetime.now() + timedelta(days=1)).replace(hour=10, minute=0, second=0, microsecond=0)
    default_pickup = start.strftime("%Y-%m-%dT%H:%M")
    default_return = (start + timedelta(days=3)).strftime("%Y-%m-%dT%H:%M")
    return render_template("vehicle_details.html", vehicle=vehicle,
                           default_pickup=default_pickup, default_return=default_return)


@app.route("/vehicles/<int:vehicle_id>/quote", methods=["POST"])
@login_required
def vehicle_quote(vehicle_id):
    """Show the cost breakdown + availability before the customer confirms."""
    if session["user"]["role"] != "customer":
        abort(403)
    vehicle = m.get_vehicle(vehicle_id)
    if not vehicle:
        abort(404)

    pickup = parse_dt(request.form.get("pickup_datetime"))
    ret = parse_dt(request.form.get("return_datetime"))
    additional = to_float(request.form.get("additional_charges"), 0.0)

    errors = []
    if not pickup or not ret:
        errors.append("Please provide valid pickup and return date/time.")
    elif ret <= pickup:
        errors.append("Return time must be after pickup time.")
    elif pickup < datetime.now():
        errors.append("Pickup time cannot be in the past.")

    available = False
    pricing = None
    if not errors:
        available = m.is_vehicle_available(vehicle_id, pickup, ret)
        pricing = m.compute_pricing(
            vehicle["rental_price_per_day"], vehicle["security_deposit"],
            pickup, ret, additional,
        )
        if not available:
            errors.append("Sorry, this vehicle is already booked for that period.")

    for e in errors:
        flash(e, "danger")

    return render_template(
        "booking.html", vehicle=vehicle, pricing=pricing, available=available,
        pickup=request.form.get("pickup_datetime"),
        ret=request.form.get("return_datetime"),
        additional_charges=additional,
    )


@app.route("/vehicles/<int:vehicle_id>/book", methods=["POST"])
@customer_required
def book_vehicle(vehicle_id):
    pickup = parse_dt(request.form.get("pickup_datetime"))
    ret = parse_dt(request.form.get("return_datetime"))
    additional = to_float(request.form.get("additional_charges"), 0.0)

    if not pickup or not ret or ret <= pickup or pickup < datetime.now():
        flash("Invalid rental period.", "danger")
        return redirect(url_for("vehicle_details", vehicle_id=vehicle_id))

    try:
        booking_id, _pricing = m.create_booking(
            current_customer_id(), vehicle_id, pickup, ret, additional
        )
    except ValueError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("vehicle_details", vehicle_id=vehicle_id))

    flash("Booking created. Please pay the deposit to confirm.", "success")
    return redirect(url_for("booking_payment", booking_id=booking_id))


# ===========================================================================
#  Customer area
# ===========================================================================
@app.route("/dashboard")
@customer_required
def dashboard():
    customer_id = current_customer_id()
    stats = m.customer_dashboard_data(customer_id)
    bookings = m.list_bookings_for_customer(customer_id)
    available = m.list_vehicles(only_available=True)[:4]
    return render_template("customer/dashboard.html", stats=stats,
                           bookings=bookings[:5], available=available)


@app.route("/my/bookings")
@customer_required
def my_bookings():
    status = request.args.get("status") or None
    bookings = m.list_bookings_for_customer(current_customer_id(), status=status)
    return render_template("customer/bookings.html", bookings=bookings, status=status)


@app.route("/my/bookings/<int:booking_id>")
@customer_required
def my_booking_detail(booking_id):
    booking = m.get_booking(booking_id)
    if not booking or booking["customer_id"] != current_customer_id():
        abort(404)
    return render_template(
        "customer/booking_detail.html", booking=booking,
        agreement=m.get_agreement(booking_id),
        payments=m.list_payments_for_booking(booking_id),
        summary=m.booking_payment_summary(booking_id),
    )


@app.route("/my/bookings/<int:booking_id>/sign", methods=["POST"])
@customer_required
def sign_agreement(booking_id):
    try:
        m.sign_agreement(booking_id, current_customer_id())
        flash("Rental agreement signed.", "success")
    except PermissionError:
        abort(404)
    return redirect(url_for("my_booking_detail", booking_id=booking_id))


@app.route("/my/bookings/<int:booking_id>/cancel", methods=["POST"])
@customer_required
def cancel_my_booking(booking_id):
    try:
        refund = m.cancel_booking(booking_id, by_customer_id=current_customer_id())
        flash("Booking cancelled. Refund processed: Rs %.2f" % refund, "success")
    except PermissionError:
        abort(403)
    except ValueError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("my_bookings"))


@app.route("/my/bookings/<int:booking_id>/pay", methods=["GET", "POST"])
@customer_required
def booking_payment(booking_id):
    booking = m.get_booking(booking_id)
    if not booking or booking["customer_id"] != current_customer_id():
        abort(404)
    summary = m.booking_payment_summary(booking_id)

    if request.method == "POST":
        amount = to_float(request.form.get("amount"), 0.0)
        method = request.form.get("method") or "Card"
        ptype = request.form.get("payment_type") or "Deposit"
        if method not in PAYMENT_METHODS:
            method = "Card"
        if amount <= 0:
            flash("Enter a valid amount.", "danger")
        elif amount > summary["balance_due"] + 0.01:
            flash("Amount exceeds the outstanding balance.", "danger")
        else:
            m.record_payment(booking_id, amount, "Rental" if ptype == "Rental" else "Deposit", method)
            # First successful payment approves the booking automatically.
            if booking["status"] == "Pending":
                m.set_booking_status(booking_id, "Approved")
            flash("Payment of Rs %.2f recorded (simulated)." % amount, "success")
            return redirect(url_for("my_booking_detail", booking_id=booking_id))

        summary = m.booking_payment_summary(booking_id)

    return render_template("payment.html", booking=booking, summary=summary,
                           payment_methods=PAYMENT_METHODS)


@app.route("/my/payments")
@customer_required
def my_payments():
    payments = m.list_payments_for_customer(current_customer_id())
    return render_template("customer/payments.html", payments=payments)


@app.route("/my/profile", methods=["GET", "POST"])
@customer_required
def profile():
    user_id = session["user"]["id"]
    if request.method == "POST":
        f = request.form
        if f.get("form") == "password":
            new = f.get("new_password") or ""
            if len(new) < 8:
                flash("Password must be at least 8 characters.", "danger")
            elif new != (f.get("confirm_password") or ""):
                flash("Passwords do not match.", "danger")
            else:
                m.change_password(user_id, new)
                flash("Password updated.", "success")
        else:
            full_name = (f.get("full_name") or "").strip()
            if len(full_name) < 3:
                flash("Please enter your full name.", "danger")
            else:
                m.update_customer_profile(
                    user_id, full_name, (f.get("phone") or "").strip(),
                    (f.get("address") or "").strip(),
                    (f.get("license_number") or "").strip(),
                    parse_date(f.get("date_of_birth")),
                )
                session["user"]["name"] = full_name
                flash("Profile updated.", "success")
        return redirect(url_for("profile"))

    return render_template("customer/profile.html", customer=m.get_customer_by_user_id(user_id))


# ===========================================================================
#  Admin area
# ===========================================================================
@app.route("/admin")
@admin_required
def admin_dashboard():
    return render_template(
        "admin/dashboard.html",
        kpi=m.admin_kpis(),
        recent=m.admin_recent_bookings(),
        upcoming=m.upcoming_maintenance(30),
        top=m.top_vehicles(5),
    )


# ---- vehicles -------------------------------------------------------------
@app.route("/admin/vehicles")
@admin_required
def admin_vehicles():
    status = request.args.get("status") or None
    return render_template("admin/vehicles.html",
                           vehicles=m.list_vehicles(status=status, order_by="v.brand"),
                           statuses=VEHICLE_STATUSES, status=status)


def _vehicle_form_payload(f):
    return {
        "registration_number": (f.get("registration_number") or "").strip().upper(),
        "brand": (f.get("brand") or "").strip(),
        "model": (f.get("model") or "").strip(),
        "category_id": to_int(f.get("category_id")),
        "manufacturing_year": to_int(f.get("manufacturing_year")),
        "fuel_type": f.get("fuel_type"),
        "transmission": f.get("transmission"),
        "seating_capacity": to_int(f.get("seating_capacity")),
        "rental_price_per_day": to_float(f.get("rental_price_per_day")),
        "security_deposit": to_float(f.get("security_deposit")),
        "current_location": (f.get("current_location") or "Main Depot").strip(),
        "status": f.get("status") or "Available",
        "last_maintenance_date": parse_date(f.get("last_maintenance_date")),
        "next_maintenance_date": parse_date(f.get("next_maintenance_date")),
    }


def _validate_vehicle(p):
    errs = []
    if not p["registration_number"]:
        errs.append("Registration number is required.")
    if not p["brand"] or not p["model"]:
        errs.append("Brand and model are required.")
    if not p["category_id"]:
        errs.append("Pick a category.")
    if not p["manufacturing_year"] or not (1990 <= p["manufacturing_year"] <= 2100):
        errs.append("Enter a valid manufacturing year.")
    if p["fuel_type"] not in FUEL_TYPES:
        errs.append("Pick a valid fuel type.")
    if p["transmission"] not in TRANSMISSIONS:
        errs.append("Pick a valid transmission.")
    if not p["seating_capacity"] or p["seating_capacity"] < 1:
        errs.append("Seating capacity must be at least 1.")
    if p["rental_price_per_day"] < 0:
        errs.append("Rental price cannot be negative.")
    if p["status"] not in VEHICLE_STATUSES:
        errs.append("Invalid status.")
    return errs


@app.route("/admin/vehicles/new", methods=["GET", "POST"])
@admin_required
def admin_vehicle_new():
    if request.method == "POST":
        payload = _vehicle_form_payload(request.form)
        errors = _validate_vehicle(payload)
        if errors:
            for e in errors:
                flash(e, "danger")
        else:
            try:
                m.create_vehicle(payload)
                flash("Vehicle added.", "success")
                return redirect(url_for("admin_vehicles"))
            except Exception as exc:  # e.g. duplicate registration_number
                flash("Could not save vehicle: %s" % exc, "danger")
        return render_template("admin/vehicle_form.html", vehicle=payload,
                               categories=m.list_categories(), fuel_types=FUEL_TYPES,
                               transmissions=TRANSMISSIONS, statuses=VEHICLE_STATUSES,
                               mode="new")
    return render_template("admin/vehicle_form.html", vehicle={},
                           categories=m.list_categories(), fuel_types=FUEL_TYPES,
                           transmissions=TRANSMISSIONS, statuses=VEHICLE_STATUSES, mode="new")


@app.route("/admin/vehicles/<int:vehicle_id>/edit", methods=["GET", "POST"])
@admin_required
def admin_vehicle_edit(vehicle_id):
    vehicle = m.get_vehicle(vehicle_id)
    if not vehicle:
        abort(404)
    if request.method == "POST":
        payload = _vehicle_form_payload(request.form)
        errors = _validate_vehicle(payload)
        if errors:
            for e in errors:
                flash(e, "danger")
        else:
            try:
                m.update_vehicle(vehicle_id, payload)
                flash("Vehicle updated.", "success")
                return redirect(url_for("admin_vehicles"))
            except Exception as exc:
                flash("Could not update vehicle: %s" % exc, "danger")
        payload["vehicle_id"] = vehicle_id
        return render_template("admin/vehicle_form.html", vehicle=payload,
                               categories=m.list_categories(), fuel_types=FUEL_TYPES,
                               transmissions=TRANSMISSIONS, statuses=VEHICLE_STATUSES,
                               mode="edit")
    return render_template("admin/vehicle_form.html", vehicle=vehicle,
                           categories=m.list_categories(), fuel_types=FUEL_TYPES,
                           transmissions=TRANSMISSIONS, statuses=VEHICLE_STATUSES, mode="edit")


@app.route("/admin/vehicles/<int:vehicle_id>/delete", methods=["POST"])
@admin_required
def admin_vehicle_delete(vehicle_id):
    try:
        m.delete_vehicle(vehicle_id)
        flash("Vehicle deleted.", "success")
    except ValueError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("admin_vehicles"))


@app.route("/admin/vehicles/<int:vehicle_id>/status", methods=["POST"])
@admin_required
def admin_vehicle_status(vehicle_id):
    status = request.form.get("status")
    if status in VEHICLE_STATUSES:
        m.set_vehicle_status(vehicle_id, status)
        flash("Status updated to %s." % status, "success")
    else:
        flash("Invalid status.", "danger")
    return redirect(request.referrer or url_for("admin_vehicles"))


@app.route("/admin/vehicles/<int:vehicle_id>/location", methods=["GET", "POST"])
@admin_required
def admin_vehicle_location(vehicle_id):
    vehicle = m.get_vehicle(vehicle_id)
    if not vehicle:
        abort(404)
    if request.method == "POST":
        loc = (request.form.get("location_name") or "").strip()
        note = (request.form.get("note") or "").strip()
        if not loc:
            flash("Location is required.", "danger")
        else:
            m.update_vehicle_location(vehicle_id, loc, note)
            flash("Location updated.", "success")
            return redirect(url_for("admin_vehicle_location", vehicle_id=vehicle_id))
    return render_template("admin/vehicle_location.html", vehicle=vehicle,
                           history=m.vehicle_location_history(vehicle_id))


# ---- categories --------------------------------------------------------
@app.route("/admin/categories", methods=["GET", "POST"])
@admin_required
def admin_categories():
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        desc = (request.form.get("description") or "").strip()
        if not name:
            flash("Category name is required.", "danger")
        else:
            try:
                m.create_category(name, desc)
                flash("Category added.", "success")
            except Exception as exc:
                flash("Could not add category: %s" % exc, "danger")
        return redirect(url_for("admin_categories"))
    return render_template("admin/categories.html",
                           categories=m.list_categories_with_counts())


@app.route("/admin/categories/<int:category_id>/delete", methods=["POST"])
@admin_required
def admin_category_delete(category_id):
    try:
        m.delete_category(category_id)
        flash("Category deleted.", "success")
    except Exception:
        flash("Cannot delete a category that still has vehicles.", "danger")
    return redirect(url_for("admin_categories"))


# ---- bookings --------------------------------------------------------
@app.route("/admin/bookings")
@admin_required
def admin_bookings():
    status = request.args.get("status") or None
    return render_template("admin/bookings.html",
                           bookings=m.list_all_bookings(status=status), status=status)


@app.route("/admin/bookings/<int:booking_id>")
@admin_required
def admin_booking_detail(booking_id):
    booking = m.get_booking(booking_id)
    if not booking:
        abort(404)
    return render_template("admin/booking_detail.html", booking=booking,
                           agreement=m.get_agreement(booking_id),
                           payments=m.list_payments_for_booking(booking_id),
                           summary=m.booking_payment_summary(booking_id))


@app.route("/admin/bookings/<int:booking_id>/status", methods=["POST"])
@admin_required
def admin_booking_status(booking_id):
    action = request.form.get("action")
    mapping = {
        "approve": "Approved", "reject": "Rejected", "activate": "Active",
        "complete": "Completed", "cancel": "Cancelled",
    }
    if action not in mapping:
        flash("Unknown action.", "danger")
    else:
        try:
            m.set_booking_status(booking_id, mapping[action])
            flash("Booking marked %s." % mapping[action], "success")
        except ValueError as exc:
            flash(str(exc), "danger")
    return redirect(request.referrer or url_for("admin_bookings"))


@app.route("/admin/bookings/<int:booking_id>/agreement", methods=["POST"])
@admin_required
def admin_update_agreement(booking_id):
    m.update_agreement(
        booking_id, request.form.get("terms") or "",
        to_int(request.form.get("odometer_start")),
        to_int(request.form.get("odometer_end")),
    )
    flash("Agreement updated.", "success")
    return redirect(url_for("admin_booking_detail", booking_id=booking_id))


# ---- customers ------------------------------------------------------
@app.route("/admin/customers")
@admin_required
def admin_customers():
    return render_template("admin/customers.html", customers=m.list_customers())


# ---- maintenance ---------------------------------------------------
@app.route("/admin/maintenance", methods=["GET", "POST"])
@admin_required
def admin_maintenance():
    if request.method == "POST":
        vehicle_id = to_int(request.form.get("vehicle_id"))
        description = (request.form.get("description") or "").strip()
        mdate = parse_date(request.form.get("maintenance_date")) or datetime.now().date()
        cost = to_float(request.form.get("cost"), 0.0)
        next_due = parse_date(request.form.get("next_due_date"))
        performed_by = (request.form.get("performed_by") or "").strip()
        under = request.form.get("set_under_maintenance") == "1"
        if not vehicle_id or not description:
            flash("Vehicle and description are required.", "danger")
        else:
            m.add_maintenance(vehicle_id, description, mdate, cost, next_due,
                              performed_by, set_under_maintenance=under)
            flash("Maintenance record added.", "success")
        return redirect(url_for("admin_maintenance"))
    return render_template("admin/maintenance.html",
                           records=m.list_maintenance(),
                           vehicles=m.list_vehicles(order_by="v.brand"),
                           upcoming=m.upcoming_maintenance(30))


# ---- reports ------------------------------------------------------
@app.route("/admin/reports")
@admin_required
def admin_reports():
    return render_template("admin/reports.html",
                           revenue=m.revenue_by_month(),
                           by_category=m.bookings_by_category(),
                           top=m.top_vehicles(10),
                           kpi=m.admin_kpis())


# ===========================================================================
#  Error handlers
# ===========================================================================
@app.errorhandler(403)
def forbidden(_e):
    return render_template("error.html", code=403,
                           message="You do not have permission to view this page."), 403


@app.errorhandler(404)
def not_found(_e):
    return render_template("error.html", code=404,
                           message="The page you requested was not found."), 404


@app.errorhandler(500)
def server_error(_e):
    return render_template("error.html", code=500,
                           message="Something went wrong on our end."), 500


@app.template_filter("money")
def money(value):
    try:
        return "Rs {:,.2f}".format(float(value))
    except (TypeError, ValueError):
        return value


@app.template_filter("dt")
def fmt_dt(value):
    if not value:
        return "-"
    if isinstance(value, str):
        return value
    return value.strftime("%d %b %Y, %H:%M")


@app.template_filter("d")
def fmt_d(value):
    if not value:
        return "-"
    if isinstance(value, str):
        return value
    return value.strftime("%d %b %Y")


if __name__ == "__main__":
    # macOS uses port 5000 for AirPlay Receiver, so default to 5001.
    port = int(os.environ.get("PORT", "5001"))
    app.run(host="0.0.0.0", port=port, debug=Config.DEBUG)
