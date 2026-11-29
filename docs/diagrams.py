"""Generate the diagrams used in the Analysis-phase report:
   - use-case diagram (Customer)
   - use-case diagram (Administrator)
   - ER diagram
Outputs PNGs at 200 DPI into the current directory.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Ellipse, Rectangle, FancyArrowPatch

BLUE = "#2f6fed"
INK = "#1b2333"
GREY = "#5a6478"
LINE = "#8792a8"


# ---------------------------------------------------------------------------
def actor(ax, x, y, label):
    ax.plot([x], [y + 0.30], marker="o", ms=11, color=INK)
    ax.plot([x, x], [y + 0.24, y - 0.10], color=INK, lw=1.6)
    ax.plot([x - 0.18, x + 0.18], [y + 0.10, y + 0.10], color=INK, lw=1.6)
    ax.plot([x, x - 0.16], [y - 0.10, y - 0.34], color=INK, lw=1.6)
    ax.plot([x, x + 0.16], [y - 0.10, y - 0.34], color=INK, lw=1.6)
    ax.text(x, y - 0.52, label, ha="center", va="top", fontsize=11, fontweight="bold")


def usecase(ax, x, y, text, w=2.6, h=0.62):
    e = Ellipse((x, y), w, h, facecolor="#eef3fe", edgecolor=BLUE, lw=1.3)
    ax.add_patch(e)
    ax.text(x, y, text, ha="center", va="center", fontsize=8.7, color=INK, wrap=True)


def connect(ax, x1, y1, x2, y2, style="-", label=None):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-",
                                 connectionstyle="arc3,rad=0.0",
                                 color=LINE, lw=1.1, linestyle=style))
    if label:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.12, label, ha="center",
                fontsize=7, style="italic", color=GREY)


def dep_arrow(ax, x1, y1, x2, y2, label):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2),
                                 arrowstyle="-|>", mutation_scale=12,
                                 color=GREY, lw=1.0, linestyle=(0, (4, 3))))
    ax.text((x1 + x2) / 2, (y1 + y2) / 2, label, ha="center", va="center",
            fontsize=7, style="italic", color=GREY,
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none"))


# ---------------------------------------------------------------------------
def build_usecase(path, title, actor_label, cases, includes=None):
    n = len(cases)
    row = 1.15
    fig, ax = plt.subplots(figsize=(11.0, 1.9 + row * n))
    top = n * row
    uc_x = 7.4
    uc_w = 4.7
    bx0, bx1 = 4.3, uc_x + uc_w / 2 + 0.5
    by0, by1 = -0.5, top + 0.1
    ax.add_patch(Rectangle((bx0, by0), bx1 - bx0, by1 - by0, fill=False,
                           edgecolor=INK, lw=1.5))
    ax.text((bx0 + bx1) / 2, by1 + 0.35, "Vehicle Rental Management System",
            ha="center", fontsize=10.5, fontweight="bold", color=INK)

    ax_x = 1.7
    actor(ax, ax_x, top / 2 - 0.3, actor_label)

    positions = {}
    for i, c in enumerate(cases):
        y = top - 0.55 - i * row
        usecase(ax, uc_x, y, c, w=uc_w, h=0.74)
        positions[c] = (uc_x, y)
        connect(ax, ax_x + 0.25, top / 2 - 0.3, uc_x - uc_w / 2, y)

    for src, dst, kind in (includes or []):
        (x1, y1), (x2, y2) = positions[src], positions[dst]
        off = 0.37
        dep_arrow(ax, x1 + uc_w / 2 - 0.2, y1 - off, x2 + uc_w / 2 - 0.2,
                  y2 + off, "«%s»" % kind)

    ax.set_xlim(0, bx1 + 0.6)
    ax.set_ylim(by0 - 0.6, by1 + 0.8)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(title, fontsize=12.5, fontweight="bold", pad=16)
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("wrote", path)


build_usecase(
    "usecase_customer.png",
    "Use-Case Diagram: Customer",
    "Customer",
    [
        "Register / Log in",
        "Browse & Filter Vehicles",
        "View Vehicle Details",
        "Check Availability & Get Quote",
        "Book a Vehicle",
        "Make Payment (Deposit / Rental)",
        "View Bookings & History",
        "View & Sign Rental Agreement",
        "Cancel Booking",
        "Manage Profile",
    ],
    includes=[
        ("Book a Vehicle", "Check Availability & Get Quote", "include"),
        ("Book a Vehicle", "Make Payment (Deposit / Rental)", "include"),
    ],
)

build_usecase(
    "usecase_admin.png",
    "Use-Case Diagram: Administrator",
    "Administrator",
    [
        "Log in (Admin)",
        "Manage Vehicles (Add / Edit / Delete)",
        "Manage Vehicle Categories",
        "Update Vehicle Status & Location",
        "Approve / Reject Booking Request",
        "Manage Booking Lifecycle",
        "Manage Rental Agreements",
        "Record Vehicle Maintenance",
        "Monitor Upcoming Maintenance",
        "View Customers",
        "View Payments & Deposits",
        "Generate Rental & Revenue Reports",
    ],
    includes=[
        ("Record Vehicle Maintenance", "Update Vehicle Status & Location", "include"),
    ],
)


# ---------------------------------------------------------------------------
#  ER diagram
# ---------------------------------------------------------------------------
def er_entity(ax, x, y, name, attrs, w=2.5):
    h = 0.34 + 0.24 * len(attrs)
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                                boxstyle="round,pad=0.02,rounding_size=0.04",
                                fc="white", ec=BLUE, lw=1.4))
    ax.add_patch(Rectangle((x - w / 2, y + h / 2 - 0.34), w, 0.34,
                           fc=BLUE, ec=BLUE))
    ax.text(x, y + h / 2 - 0.17, name, ha="center", va="center",
            fontsize=8.6, color="white", fontweight="bold")
    for i, a in enumerate(attrs):
        ax.text(x - w / 2 + 0.12, y + h / 2 - 0.34 - 0.20 - i * 0.24, a,
                ha="left", va="center", fontsize=7.0, color=INK)
    return {"x": x, "y": y, "w": w, "h": h}


def anchor(e, side):
    x, y, w, h = e["x"], e["y"], e["w"], e["h"]
    return {
        "top": (x, y + h / 2), "bottom": (x, y - h / 2),
        "left": (x - w / 2, y), "right": (x + w / 2, y),
    }[side]


def er_rel(ax, a1, a2, c1, c2, label, lab_dx=0.0, lab_dy=0.0):
    (x1, y1), (x2, y2) = a1, a2
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-",
                                 color=LINE, lw=1.3, shrinkA=2, shrinkB=2))
    ux, uy = (x2 - x1), (y2 - y1)
    d = (ux ** 2 + uy ** 2) ** 0.5 or 1
    ux, uy = ux / d, uy / d
    for (bx, by, txt) in ((x1, y1, c1), (x2, y2, c2)):
        sgn = 1 if (bx, by) == (x1, y1) else -1
        ax.text(bx + sgn * ux * 0.5, by + sgn * uy * 0.5, txt, fontsize=8,
                color=INK, fontweight="bold", ha="center", va="center",
                bbox=dict(boxstyle="circle,pad=0.18", fc="#fff2dd", ec=GREY, lw=0.6))
    ax.text((x1 + x2) / 2 + lab_dx, (y1 + y2) / 2 + lab_dy, label, fontsize=7.5,
            style="italic", color=GREY, ha="center", va="center",
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none"))


fig, ax = plt.subplots(figsize=(17, 12))

users = er_entity(ax, 3.4, 12.6, "USERS",
                  ["PK  user_id", "email (UQ)", "password_hash", "full_name",
                   "phone", "role"])
cats = er_entity(ax, 13.0, 12.9, "VEHICLE_CATEGORIES",
                 ["PK  category_id", "name (UQ)", "description"])
customers = er_entity(ax, 1.9, 8.4, "CUSTOMERS",
                      ["PK  customer_id", "FK  user_id (UQ)", "address",
                       "license_number", "date_of_birth"])
admins = er_entity(ax, 5.6, 8.9, "ADMINS",
                   ["PK  admin_id", "FK  user_id (UQ)", "designation"])
vehicles = er_entity(ax, 13.0, 7.9, "VEHICLES",
                     ["PK  vehicle_id", "registration_number (UQ)",
                      "brand / model", "FK  category_id",
                      "fuel_type / transmission", "rental_price_per_day",
                      "security_deposit", "status", "current_location",
                      "last / next_maintenance_date"])
bookings = er_entity(ax, 7.2, 4.6, "BOOKINGS",
                     ["PK  booking_id", "FK  customer_id", "FK  vehicle_id",
                      "pickup_datetime", "return_datetime", "rental_days",
                      "daily_rate / rental_charge", "discount / tax / deposit",
                      "total_amount", "status"])
payments = er_entity(ax, 2.4, 1.1, "PAYMENTS",
                     ["PK  payment_id", "FK  booking_id", "amount",
                      "payment_type", "method", "status", "transaction_ref",
                      "paid_at"])
agree = er_entity(ax, 7.2, 0.8, "RENTAL_AGREEMENTS",
                  ["PK  agreement_id", "FK  booking_id (UQ)", "terms",
                   "agreement_date", "signed_by_customer",
                   "odometer_start / end"])
maint = er_entity(ax, 12.6, 2.7, "MAINTENANCE",
                  ["PK  maintenance_id", "FK  vehicle_id", "description",
                   "maintenance_date", "cost", "next_due_date", "performed_by"])
locs = er_entity(ax, 16.5, 3.0, "VEHICLE_LOCATIONS",
                 ["PK  location_id", "FK  vehicle_id", "location_name",
                  "note", "updated_at"])

er_rel(ax, anchor(users, "bottom"), anchor(customers, "top"), "1", "1", "is a")
er_rel(ax, anchor(users, "bottom"), anchor(admins, "top"), "1", "1", "is a")
er_rel(ax, anchor(cats, "bottom"), anchor(vehicles, "top"), "1", "N", "classifies")
er_rel(ax, anchor(customers, "bottom"), anchor(bookings, "left"), "1", "N", "places")
er_rel(ax, anchor(vehicles, "left"), anchor(bookings, "right"), "1", "N", "is booked in")
er_rel(ax, anchor(bookings, "bottom"), anchor(payments, "top"), "1", "N", "receives")
er_rel(ax, anchor(bookings, "bottom"), anchor(agree, "top"), "1", "1", "governed by", lab_dx=0.9)
er_rel(ax, anchor(vehicles, "bottom"), anchor(maint, "top"), "1", "N", "undergoes")
er_rel(ax, anchor(vehicles, "bottom"), anchor(locs, "top"), "1", "N", "tracked at", lab_dx=1.2)

ax.set_xlim(0, 18.6)
ax.set_ylim(-0.5, 14.6)
ax.set_aspect("equal")
ax.axis("off")
ax.set_title("Entity-Relationship Diagram", fontsize=14,
             fontweight="bold", pad=12)
fig.savefig("er_diagram.png", dpi=200, bbox_inches="tight")
plt.close(fig)
print("wrote er_diagram.png")
