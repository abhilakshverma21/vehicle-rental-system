/* Build the UEI712 project report (Project Selection + Analysis phase, up to 2.1.2)
   for the Vehicle Rental Management System. Output: report.docx */
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType,
  Table, TableRow, TableCell, WidthType, BorderStyle, ShadingType,
  ImageRun, PageBreak, Header, Footer, PageNumber, TableOfContents,
  LevelFormat, TabStopType, TabStopPosition,
} = require("docx");

const DIR = __dirname;
const ACCENT = "2F6FED";
const HEAD_SHADE = "EEF2FB";
const TABLE_W = 9360;

/* ---------- text helpers ---------- */
const t = (text, opts = {}) => new TextRun({ text, ...opts });
const p = (text, opts = {}) =>
  new Paragraph({
    spacing: { after: 120, line: 300 },
    alignment: opts.align || AlignmentType.JUSTIFIED,
    children: Array.isArray(text) ? text : [t(text, opts)],
    ...(opts.bullet ? { bullet: { level: 0 } } : {}),
    ...(opts.spacing ? { spacing: opts.spacing } : {}),
  });
const bullet = (text) =>
  new Paragraph({ bullet: { level: 0 }, spacing: { after: 80, line: 290 },
    alignment: AlignmentType.JUSTIFIED, children: [t(text)] });
const step = (n, text) =>
  new Paragraph({ spacing: { after: 60, line: 285 }, alignment: AlignmentType.JUSTIFIED,
    indent: { left: 220, hanging: 220 }, children: [t(n + ".  ", { bold: true }), t(text)] });
const h1 = (text) => new Paragraph({ heading: HeadingLevel.HEADING_1, spacing: { before: 320, after: 160 }, children: [t(text, { bold: true })] });
const h2 = (text) => new Paragraph({ heading: HeadingLevel.HEADING_2, spacing: { before: 260, after: 140 }, children: [t(text, { bold: true })] });
const h3 = (text) => new Paragraph({ heading: HeadingLevel.HEADING_3, spacing: { before: 220, after: 120 }, children: [t(text, { bold: true })] });
const sub = (text) => new Paragraph({ spacing: { before: 160, after: 100 }, children: [t(text, { bold: true, color: "1B2333" })] });

/* ---------- image helper (reads PNG IHDR for size) ---------- */
function img(file, targetW, caption) {
  const data = fs.readFileSync(path.join(DIR, file));
  const w = data.readUInt32BE(16), h = data.readUInt32BE(20);
  const width = targetW, height = Math.round((targetW * h) / w);
  const out = [
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 60 },
      children: [new ImageRun({ type: "png", data, transformation: { width, height } })] }),
  ];
  if (caption)
    out.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 },
      children: [t(caption, { italics: true, size: 18, color: "5A6478" })] }));
  return out;
}

/* ---------- table helpers ---------- */
const noBorder = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
const thinBorder = { style: BorderStyle.SINGLE, size: 4, color: "C9D2E3" };

function cellChildren(content) {
  const arr = Array.isArray(content) ? content : [content];
  return arr.map((c) => (typeof c === "string" ? p(c, { spacing: { after: 60 } }) : c));
}
function cell(content, width, shade) {
  return new TableCell({
    width: { size: width, type: WidthType.DXA },
    margins: { top: 70, bottom: 70, left: 110, right: 110 },
    shading: shade ? { type: ShadingType.CLEAR, color: "auto", fill: shade } : undefined,
    children: cellChildren(content),
  });
}

/* key/value spec table (2 cols) */
function kvTable(rows, labelW = 2200) {
  const valW = TABLE_W - labelW;
  return new Table({
    width: { size: TABLE_W, type: WidthType.DXA },
    columnWidths: [labelW, valW],
    borders: { top: thinBorder, bottom: thinBorder, left: thinBorder, right: thinBorder,
      insideHorizontal: thinBorder, insideVertical: thinBorder },
    rows: rows.map(([k, v]) => new TableRow({
      children: [
        cell([p(k, { bold: true, spacing: { after: 0 } })], labelW, HEAD_SHADE),
        cell(v, valW),
      ],
    })),
  });
}

/* generic grid table: header row + body rows, given column widths */
function gridTable(headers, bodyRows, widths) {
  const mk = (vals, isHead) =>
    new TableRow({
      tableHeader: isHead || undefined,
      children: vals.map((v, i) =>
        cell(isHead ? [p(v, { bold: true, spacing: { after: 0 } })] : v, widths[i], isHead ? HEAD_SHADE : undefined)),
    });
  return new Table({
    width: { size: TABLE_W, type: WidthType.DXA },
    columnWidths: widths,
    borders: { top: thinBorder, bottom: thinBorder, left: thinBorder, right: thinBorder,
      insideHorizontal: thinBorder, insideVertical: thinBorder },
    rows: [mk(headers, true), ...bodyRows.map((r) => mk(r, false))],
  });
}

const spacer = (h = 120) => new Paragraph({ spacing: { after: h }, children: [t("")] });

/* =========================================================================
   TITLE PAGE
   ========================================================================= */
const centre = (text, opts = {}) =>
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: opts.after || 120 },
    children: [t(text, opts)] });

const titlePage = [
  centre("UEI712 – Software Engineering Lab", { size: 20, color: "5A6478", after: 40 }),
  centre("(Cover Page & Title Page)", { size: 18, italics: true, color: "5A6478", after: 600 }),
  spacer(200),
  centre("VEHICLE RENTAL MANAGEMENT SYSTEM", { bold: true, size: 40, after: 60 }),
  centre("“RentWheels”", { bold: true, size: 28, color: ACCENT, after: 500 }),
  centre("UEI712 Software Engineering Project Report", { size: 24, after: 60 }),
  centre("END-Semester Evaluation", { bold: true, size: 22, after: 500 }),
  spacer(160),
  centre("Submitted by:", { bold: true, size: 22, after: 140 }),
  centre("(<Roll Number>)   <NAME>", { size: 22, after: 80 }),
  centre("(<Roll Number>)   <NAME>", { size: 22, after: 80 }),
  centre("(<Roll Number>)   <NAME>", { size: 22, after: 80 }),
  centre("(<Roll Number>)   <NAME>", { size: 22, after: 360 }),
  centre("BE Fourth Year, EIC", { size: 22, after: 60 }),
  centre("Group No: <Group No>", { size: 22, after: 420 }),
  centre("Submitted to:", { bold: true, size: 22, after: 120 }),
  centre("<Name of the Faculty>", { size: 22, after: 500 }),
  spacer(200),
  centre("Computer Science and Engineering Department", { size: 22, after: 60 }),
  centre("Thapar Institute of Engineering & Technology (TIET), Patiala", { size: 22, after: 60 }),
  centre("September 2026", { size: 22, after: 60 }),
  new Paragraph({ children: [new PageBreak()] }),
];

/* =========================================================================
   TABLE OF CONTENTS
   ========================================================================= */
const toc = [
  h1("Table of Contents"),
  p("The report below covers the Project Selection Phase and the Analysis Phase up to Section 2.1.2 (Use Case Templates), as per the prescribed table of contents. Remaining analysis items (2.2 onward), the Design, Implementation and Testing phases are outside the scope of this submission.",
    { size: 20, color: "5A6478" }),
  spacer(80),
  new TableOfContents("Contents", { hyperlink: true, headingStyleRange: "1-3" }),
  p("(In Microsoft Word: right-click the list above and choose “Update Field” to fill in the page numbers.)",
    { size: 18, italics: true, color: "5A6478" }),
  new Paragraph({ children: [new PageBreak()] }),
];

/* =========================================================================
   1. PROJECT SELECTION PHASE
   ========================================================================= */
const phase1 = [
  h1("1.  Project Selection Phase"),
  p("This phase establishes what will be built and on what terms. It records the formal software bid the team submitted in response to the project brief, followed by a consolidated project overview that fixes the purpose, scope, users, environment and constraints of the proposed system."),

  h2("1.1  Software Bid"),
  p("This section presents the software bid submitted by the project team (Group No. <Group No>) for the UEI712 Software Engineering Lab. The bid proposes the design and development of RentWheels, a web-based Vehicle Rental Management System, and states the scope, deliverables, technology, effort, schedule and an indicative (notional) cost on which the team is willing to undertake the work."),

  sub("1.1.1  Bid Reference Details"),
  kvTable([
    ["Bid Title", "Development of “RentWheels” – a web-based Vehicle Rental Management System"],
    ["Submitted By", "Project Team, Group No. <Group No>, BE Fourth Year (EIC), Computer Science and Engineering Department, TIET Patiala"],
    ["Submitted To", "<Name of the Faculty>, Course Coordinator – UEI712 Software Engineering Lab"],
    ["Date of Submission", "September 2026"],
    ["Bid Validity", "90 days from the date of submission"],
    ["Proposed Delivery", "End of semester (approximately 12 weeks from award)"],
    ["Engagement Type", "Fixed-scope academic project; effort and cost figures are notional, for estimation practice only"],
  ]),
  spacer(),

  sub("1.1.2  Problem Statement"),
  p("A vehicle rental agency that manages its cars, bikes and commercial vehicles through paper forms and spreadsheets faces recurring operational problems:"),
  bullet("Customers cannot see real-time availability, so enquiries and confirmations are slow and often made by phone."),
  bullet("The same vehicle is occasionally promised to two customers for overlapping dates (double booking), leading to cancellations and loss of goodwill."),
  bullet("Rental charges, discounts, taxes and security deposits are computed by hand, which is error-prone and inconsistent between staff."),
  bullet("Records for bookings, payments, deposits, rental agreements and vehicle maintenance are kept in separate files, making reconciliation and audit difficult."),
  bullet("Management has no consolidated view of fleet utilisation, active rentals, revenue or upcoming maintenance."),
  p("The agency therefore needs a single web application that digitises the rental workflow end-to-end and enforces the business rules automatically."),
  spacer(),

  sub("1.1.3  Proposed Solution and Scope"),
  p("RentWheels is proposed as a three-tier web application: an HTML/CSS/JavaScript front end, a Python/Flask application layer, and a PostgreSQL relational database accessed through parameterised SQL. It supports two roles – Customer and Administrator – with session-based authentication and role-based access control."),
  p("In scope:", { spacing: { after: 60 } }),
  bullet("Customer registration and secure login; profile and password management."),
  bullet("Vehicle catalogue with filtering by category, price, fuel type, transmission and availability, and a detailed vehicle view."),
  bullet("Availability check and automatic quotation with a full cost breakdown before booking."),
  bullet("Online booking with a guarantee that a vehicle cannot be double-booked for overlapping periods."),
  bullet("Simulated payment of security deposit and rental amount, with recorded transaction references."),
  bullet("Booking cancellation with an automatic refund calculated from the cancellation policy."),
  bullet("Rental agreement generation and customer sign-off; customer dashboard with current and past bookings and payment history."),
  bullet("Administrator management of vehicles (add / edit / delete), vehicle categories, and vehicle status and location (with history)."),
  bullet("Administrator management of the booking lifecycle: approve, reject, start, complete or cancel."),
  bullet("Recording of vehicle maintenance, monitoring of upcoming maintenance, and viewing of all payments and deposits."),
  bullet("Administrator dashboard with fleet and revenue KPIs and basic rental / revenue reports."),
  p("Out of scope:", { spacing: { after: 60 } }),
  bullet("Real payment-gateway settlement, refunds to real instruments, or accounting / GST filing integration."),
  bullet("GPS / telematics hardware and live vehicle tracking."),
  bullet("Native mobile applications (the web UI is responsive but browser-based)."),
  bullet("Multi-branch or franchise operations, insurance-claim processing, and driver / chauffeur allocation."),
  bullet("Self-service creation of administrator accounts (admins are provisioned directly in the database by design)."),
  spacer(),

  sub("1.1.4  Deliverables"),
  bullet("Software Requirements Specification (IEEE format) together with the analysis models – use-case diagrams and templates, ER diagram, activity / swim-lane diagrams and DFDs."),
  bullet("Design models – class, sequence, collaboration and state-chart diagrams."),
  bullet("A normalised PostgreSQL schema (DDL) with constraints and sample seed data."),
  bullet("The complete Flask application source: backend routes, data-access layer, HTML templates, CSS and JavaScript."),
  bullet("Test plan, test cases and peer test reports."),
  bullet("Project report, plus database setup and run instructions (README)."),
  bullet("A working demonstration and source-code walkthrough."),
  spacer(),

  sub("1.1.5  Technology Stack Offered"),
  kvTable([
    ["Front end", "HTML5, CSS3 (single hand-written responsive stylesheet), vanilla JavaScript"],
    ["Application layer", "Python 3, Flask (routing, sessions, templating with Jinja2)"],
    ["Database", "PostgreSQL 12+"],
    ["Database access", "psycopg2 driver using parameterised queries (no string-built SQL); explicit transactions"],
    ["Authentication & security", "Flask server-side sessions, Werkzeug password hashing (pbkdf2:sha256), role-based route guards, server-side validation"],
    ["Tools & environment", "Visual Studio Code, Git for version control, virtualenv for dependency isolation"],
  ], 2600),
  spacer(),

  sub("1.1.6  Effort and Indicative Cost Estimate"),
  p("Effort is estimated bottom-up by phase. The rate shown is a notional student-consultancy rate used only to practise costing; no monetary charge is associated with this academic project."),
  gridTable(
    ["Phase", "Person-hours", "Notional cost @ ₹250/hr"],
    [
      ["Requirements gathering & analysis", "40", "₹10,000"],
      ["System & database design", "36", "₹9,000"],
      ["Implementation (backend, DB, UI)", "90", "₹22,500"],
      ["Testing (unit, integration, peer)", "30", "₹7,500"],
      ["Documentation & deployment", "24", "₹6,000"],
      ["Project management & reviews", "20", "₹5,000"],
      ["Total", "240", "₹60,000 (notional)"],
    ],
    [4600, 2200, 2560]
  ),
  p("Infrastructure cost is nil: all tools are open-source and the database runs locally on the development / evaluation machine.", { spacing: { before: 100 } }),
  spacer(),

  sub("1.1.7  Indicative Schedule (12 weeks)"),
  gridTable(
    ["Weeks", "Activity", "Milestone / output"],
    [
      ["1 – 2", "Requirement study, feasibility, bid preparation", "Software bid, project overview"],
      ["3 – 4", "Analysis: use cases & templates, ER model, DFDs, SRS", "Approved SRS and analysis models"],
      ["5 – 6", "Design: class, sequence, collaboration, state-chart", "Design document"],
      ["7 – 10", "Implementation of database, backend and UI", "Working application, incremental demos"],
      ["10 – 11", "Testing: test plan, cases, peer testing, fixes", "Test reports"],
      ["12", "Final documentation, report, demonstration", "Project report and submission"],
    ],
    [1200, 4560, 3600]
  ),
  spacer(),

  sub("1.1.8  Team and Responsibilities"),
  gridTable(
    ["Member", "Primary role", "Key responsibilities"],
    [
      ["<NAME> (<Roll Number>)", "Team lead / Requirements", "Coordination, SRS, use-case modelling, reviews"],
      ["<NAME> (<Roll Number>)", "Backend & Database", "Schema design, Flask routes, data-access layer, transactions"],
      ["<NAME> (<Roll Number>)", "Frontend & UI", "Templates, responsive CSS, client-side validation and estimates"],
      ["<NAME> (<Roll Number>)", "QA & Documentation", "Test plan and cases, peer testing, report and user guide"],
    ],
    [2600, 2400, 4360]
  ),
  spacer(),

  sub("1.1.9  Assumptions"),
  bullet("Requirements are stable once the SRS is signed off; further changes go through a change request."),
  bullet("The agency operates from a single location; no multi-branch logic is required."),
  bullet("Payments are simulated within the application; no external gateway is integrated."),
  bullet("A single administrator role is sufficient; administrator accounts are created in the database."),
  bullet("A PostgreSQL server is available on the deployment / evaluation machine."),
  bullet("Evaluation is against the agreed in-scope use cases."),
  spacer(),

  sub("1.1.10  Acceptance Criteria"),
  bullet("Every in-scope use case can be demonstrated end-to-end."),
  bullet("It is impossible to create two active bookings for the same vehicle with overlapping pickup / return periods."),
  bullet("The displayed cost breakdown (rental, discount, tax, deposit, payable) matches the agreed pricing rules."),
  bullet("Role-based access is enforced: customers cannot reach administrator functions or other customers’ data."),
  bullet("All database access uses parameterised queries; the schema is in third normal form with enforced foreign keys."),
  bullet("The report, SRS and test artefacts are delivered."),
  new Paragraph({ children: [new PageBreak()] }),

  /* ---------------- 1.2 PROJECT OVERVIEW ---------------- */
  h2("1.2  Project Overview"),
  p("This section gives a consolidated picture of the system that the rest of the report analyses and designs."),

  sub("1.2.1  Purpose"),
  p("The purpose of RentWheels is to digitise and simplify the process of renting vehicles. It lets customers browse an always-current catalogue, check availability for specific dates, see a transparent cost breakdown, book and pay online, and manage their bookings and rental agreements. In parallel it gives the agency an administrative back office to manage the fleet, vehicle categories, bookings and approvals, rental agreements, payments and deposits, and vehicle maintenance, with dashboards and basic reports for oversight."),

  sub("1.2.2  Product Perspective"),
  p("RentWheels is a new, self-contained web application rather than a component of a larger product. It follows a classic three-tier architecture:"),
  bullet("Presentation tier – HTML pages rendered by Jinja2 templates, styled with one responsive stylesheet, with light JavaScript for a live cost estimate and confirmation prompts."),
  bullet("Application tier – a Flask application providing routes for authentication, browsing, availability, booking, payment, cancellation, dashboards and all administrative functions; it holds the business rules (pricing, double-booking guard, cancellation policy, status transitions)."),
  bullet("Data tier – a PostgreSQL database of ten normalised tables accessed only through a parameterised data-access layer; multi-statement operations run inside transactions."),

  sub("1.2.3  User Classes and Characteristics"),
  gridTable(
    ["User class", "Description", "Privileges"],
    [
      ["Guest / Visitor", "Unauthenticated user evaluating the service. Comfortable with basic web browsing.", "Browse and filter the catalogue; view vehicle details; register."],
      ["Registered Customer", "Individual who rents vehicles. Everyday web / smartphone user.", "All guest actions plus: book, pay (simulated), view and sign agreements, view booking and payment history, cancel bookings, manage own profile."],
      ["Administrator", "Agency staff member responsible for operations. Familiar with back-office tools.", "Manage vehicles and categories; manage booking lifecycle and approvals; manage rental agreements; record maintenance; view customers, payments and reports; view KPI dashboard."],
    ],
    [1900, 4260, 3200]
  ),
  spacer(),

  sub("1.2.4  Operating Environment"),
  kvTable([
    ["Client", "Any modern desktop or mobile web browser (Chrome, Firefox, Edge, Safari); no plug-ins required"],
    ["Server", "Python 3.8+, Flask; development server for the demo, any WSGI server for deployment"],
    ["Database", "PostgreSQL 12 or later, reachable over a local connection or a connection URL"],
    ["Operating system", "Cross-platform (developed and tested on macOS; runs on Linux / Windows)"],
  ], 2200),
  spacer(),

  sub("1.2.5  Key Features"),
  p("Customer side:", { spacing: { after: 60 } }),
  bullet("Secure registration and login; profile and password management."),
  bullet("Catalogue browsing with multi-criteria filters, keyword search and sorting."),
  bullet("Date / time selection, live in-browser estimate, and an authoritative server-side quotation with full cost breakdown."),
  bullet("Booking with double-booking prevention; simulated deposit and rental payment; automatic booking approval on first successful payment."),
  bullet("Rental agreement viewing and sign-off; booking cancellation with policy-based refund."),
  bullet("Dashboard of current bookings, history and payments."),
  p("Administrator side:", { spacing: { after: 60 } }),
  bullet("Fleet CRUD with validation; category management; vehicle status changes and location updates with an audit trail."),
  bullet("Booking queue with approve / reject / start / complete / cancel actions that keep vehicle status consistent."),
  bullet("Rental-agreement editing (terms, odometer readings)."),
  bullet("Maintenance recording, and a 30-day upcoming-maintenance monitor."),
  bullet("Views of all customers, all payments / deposits / refunds, and revenue-by-month, by-category and top-vehicle reports."),
  bullet("KPI dashboard: total / available / rented / under-maintenance vehicles, total bookings, active rentals, pending approvals and revenue collected."),
  spacer(),

  sub("1.2.6  Design and Implementation Constraints"),
  bullet("The application must use Flask and PostgreSQL, with SQL written explicitly (no ORM) to demonstrate database concepts."),
  bullet("All user-supplied values must reach the database only through query parameters."),
  bullet("Authentication is session-based; passwords are stored only as salted hashes."),
  bullet("The interface must be responsive and built with hand-written HTML/CSS (no UI framework)."),
  bullet("Payments are simulated; no real funds move."),
  bullet("The work must fit an academic semester and a four-member team."),
  spacer(),

  sub("1.2.7  Assumptions and Dependencies"),
  bullet("A running PostgreSQL instance and Python 3.8+ are available in the target environment."),
  bullet("Customers supply valid identification (driving-licence number) at registration."),
  bullet("System date / time on the server is correct, since availability and cancellation windows depend on it."),
  bullet("One agency location and one currency (Indian Rupee) are assumed."),
  bullet("The pricing parameters (tax rate, long-rental discount, cancellation window) are configuration values and may be tuned without code changes."),
  new Paragraph({ children: [new PageBreak()] }),
];

/* =========================================================================
   2. ANALYSIS PHASE
   ========================================================================= */
const phase2 = [
  h1("2.  Analysis Phase"),
  p("The analysis phase turns the agreed scope into precise models of behaviour and data. This submission covers Section 2.1 – the use-case view of system behaviour and the entity-relationship view of persistent data – up to and including the fully-dressed use-case templates in Section 2.1.2."),

  h2("2.1  Use Cases and ER Diagrams"),
  p("Two complementary models are presented here. The use-case model captures the functional requirements as interactions between external actors and the system. The entity-relationship (ER) model captures the data the system must store and the relationships and integrity rules among that data. Together they are the foundation for the Software Requirements Specification and for the design phase."),

  sub("2.1.1(a)  Actors"),
  gridTable(
    ["Actor", "Type", "Role in the system"],
    [
      ["Customer", "Primary", "Registers and logs in, browses and filters vehicles, checks availability, books a vehicle, pays the deposit / rental, views and signs the rental agreement, views booking and payment history, and cancels bookings."],
      ["Administrator", "Primary", "Manages the vehicle fleet and categories, processes and progresses bookings, manages rental agreements, records and monitors maintenance, and views customers, payments and reports."],
      ["Guest / Visitor", "Secondary", "Unauthenticated visitor who can only browse and filter the catalogue and view vehicle details; must register to do anything further."],
    ],
    [1800, 1400, 6160]
  ),
  spacer(),

  sub("2.1.1(b)  Entity-Relationship Model"),
  p("The persistent data is organised into ten normalised tables (third normal form) with primary keys, foreign keys and CHECK constraints. The ER diagram is shown in Figure 2.1; the entities and relationships are then described."),
  ...img("er_diagram.png", 630, "Figure 2.1 – Entity-Relationship Diagram for RentWheels"),
  gridTable(
    ["Entity", "Purpose", "Key attributes"],
    [
      ["USERS", "One login account per person; drives authorisation.", "user_id (PK), email (unique), password_hash, full_name, phone, role {customer, admin}"],
      ["CUSTOMERS", "Profile for accounts with role = customer.", "customer_id (PK), user_id (FK, unique), address, license_number, date_of_birth"],
      ["ADMINS", "Profile for accounts with role = admin.", "admin_id (PK), user_id (FK, unique), designation"],
      ["VEHICLE_CATEGORIES", "Classification of vehicles (Hatchback, Sedan, SUV, Bike, Van, Luxury).", "category_id (PK), name (unique), description"],
      ["VEHICLES", "The rentable fleet.", "vehicle_id (PK), registration_number (unique), brand, model, category_id (FK), manufacturing_year, fuel_type, transmission, seating_capacity, rental_price_per_day, security_deposit, current_location, status {Available, Reserved, Rented, Under Maintenance, Inactive}, last / next_maintenance_date"],
      ["BOOKINGS", "A rental contract with a full, snapshotted price breakdown.", "booking_id (PK), customer_id (FK), vehicle_id (FK), pickup_datetime, return_datetime, rental_days, daily_rate, rental_charge, additional_charges, discount_amount, tax_amount, security_deposit, total_amount, status {Pending, Approved, Rejected, Active, Completed, Cancelled}"],
      ["PAYMENTS", "Deposit, rental and refund entries against a booking.", "payment_id (PK), booking_id (FK), amount, payment_type {Deposit, Rental, Refund}, method, status, transaction_ref, paid_at"],
      ["RENTAL_AGREEMENTS", "One legal agreement per booking.", "agreement_id (PK), booking_id (FK, unique), terms, agreement_date, signed_by_customer, odometer_start / end"],
      ["MAINTENANCE", "Service history and next-due tracking per vehicle.", "maintenance_id (PK), vehicle_id (FK), description, maintenance_date, cost, next_due_date, performed_by"],
      ["VEHICLE_LOCATIONS", "Audit trail of where each vehicle has been stationed.", "location_id (PK), vehicle_id (FK), location_name, note, updated_at"],
    ],
    [1900, 2900, 4560]
  ),
  spacer(),
  p("Relationships:", { spacing: { after: 60 } }),
  gridTable(
    ["Relationship", "Cardinality", "Meaning"],
    [
      ["USERS – CUSTOMERS", "1 : 1", "Each customer login has exactly one customer profile."],
      ["USERS – ADMINS", "1 : 1", "Each administrator login has exactly one admin profile."],
      ["VEHICLE_CATEGORIES – VEHICLES", "1 : N", "A category classifies many vehicles; each vehicle has one category."],
      ["CUSTOMERS – BOOKINGS", "1 : N", "A customer places many bookings; each booking belongs to one customer."],
      ["VEHICLES – BOOKINGS", "1 : N", "A vehicle appears in many bookings over time; each booking is for one vehicle."],
      ["BOOKINGS – PAYMENTS", "1 : N", "A booking receives many payment entries (deposit, rental, refund)."],
      ["BOOKINGS – RENTAL_AGREEMENTS", "1 : 1", "Each booking is governed by exactly one rental agreement."],
      ["VEHICLES – MAINTENANCE", "1 : N", "A vehicle undergoes many maintenance events."],
      ["VEHICLES – VEHICLE_LOCATIONS", "1 : N", "A vehicle’s location is recorded many times, forming a history."],
    ],
    [3200, 1400, 4760]
  ),
  spacer(),
  p("Key integrity and business rules enforced by the data model:", { spacing: { after: 60 } }),
  bullet("Referential integrity is guaranteed by foreign keys; deleting a user cascades to its profile row."),
  bullet("A vehicle that is referenced by any booking cannot be hard-deleted; it can only be set to Inactive."),
  bullet("No two bookings in status Pending, Approved or Active may have overlapping pickup / return periods for the same vehicle (the double-booking guard)."),
  bullet("Monetary values are stored as a complete breakdown on the booking row, so later price changes never alter historical bookings."),
  bullet("All status fields are restricted to their defined sets by CHECK constraints."),
  new Paragraph({ children: [new PageBreak()] }),

  /* ---------------- 2.1.1 USE-CASE DIAGRAMS ---------------- */
  h3("2.1.1  Use-Case Diagrams"),
  p("The system boundary encloses all RentWheels functionality. Two primary actors interact with it – the Customer and the Administrator – and a secondary Guest actor represents unauthenticated browsing. Association lines link an actor to each use case it initiates. A «include» relationship shows that one use case always uses the behaviour of another."),
  ...img("usecase_customer.png", 460, "Figure 2.2 – Use-Case Diagram: Customer"),
  p("Customer use cases: Register / Log in; Browse & Filter Vehicles; View Vehicle Details; Check Availability & Get Quote; Book a Vehicle; Make Payment (Deposit / Rental); View Bookings & History; View & Sign Rental Agreement; Cancel Booking; Manage Profile."),
  p("«include» relationships: Book a Vehicle «include» Check Availability & Get Quote, and Book a Vehicle «include» Make Payment (Deposit / Rental) — a booking is only usable once availability is confirmed and the deposit is paid."),
  ...img("usecase_admin.png", 430, "Figure 2.3 – Use-Case Diagram: Administrator"),
  p("Administrator use cases: Log in; Manage Vehicles (Add / Edit / Delete); Manage Vehicle Categories; Update Vehicle Status & Location; Approve / Reject Booking Request; Manage Booking Lifecycle (start / complete / cancel); Manage Rental Agreements; Record Vehicle Maintenance; Monitor Upcoming Maintenance; View Customers; View Payments & Deposits; Generate Rental & Revenue Reports."),
  p("«include» relationship: Record Vehicle Maintenance «include» Update Vehicle Status & Location — recording service can also move the vehicle to “Under Maintenance” and change where it is stationed."),
  p("A Guest can reach only Browse & Filter Vehicles and View Vehicle Details; every other use case requires authentication, and administrator use cases additionally require the admin role."),
  new Paragraph({ children: [new PageBreak()] }),

  /* ---------------- 2.1.2 USE CASE TEMPLATES ---------------- */
  h3("2.1.2  Use Case Templates"),
  p("The following fully-dressed use-case descriptions specify the significant scenarios identified in Section 2.1.1. Each template uses a standard format: identifier and name, primary actor, stakeholders and interests, pre- and post-conditions, trigger, main success scenario, extensions (alternative flows), exceptions, and applicable business rules."),
];

/* ---- use-case template builder ---- */
function uc(spec) {
  const rows = [
    ["Use Case ID", spec.id],
    ["Use Case Name", spec.name],
    ["Primary Actor", spec.actor],
    ["Stakeholders & Interests", spec.stakeholders.map((s) => bullet(s))],
    ["Preconditions", spec.pre.map((s) => bullet(s))],
    ["Trigger", spec.trigger],
    ["Main Success Scenario", spec.mss.map((s, i) => step(i + 1, s))],
    ["Alternative Flows", spec.alt.map((s) => bullet(s))],
    ["Exceptions", spec.exc.map((s) => bullet(s))],
    ["Postconditions (Success Guarantee)", spec.post.map((s) => bullet(s))],
    ["Business Rules", spec.rules.map((s) => bullet(s))],
    ["Frequency of Use", spec.freq],
  ];
  return [
    new Paragraph({ spacing: { before: 220, after: 100 }, keepNext: true,
      children: [t(spec.id + " – " + spec.name, { bold: true, size: 24, color: ACCENT })] }),
    kvTable(rows, 2600),
    spacer(160),
  ];
}

const templates = [
  uc({
    id: "UC-01", name: "Register Account", actor: "Guest / Visitor (prospective Customer)",
    stakeholders: [
      "Visitor – wants an account so they can book vehicles.",
      "Agency – wants accurate, unique customer records with contact and driving-licence details.",
    ],
    pre: ["The user is not logged in.", "The email address is not already registered."],
    trigger: "The visitor selects “Sign up”.",
    mss: [
      "The visitor opens the registration form.",
      "The visitor enters full name, email, phone, password and confirmation, address, driving-licence number and date of birth.",
      "The system validates the input: email format, password length (≥ 8), password and confirmation match, phone pattern, and that the email is unique.",
      "The system hashes the password (pbkdf2:sha256) and, in a single transaction, creates a USERS row with role = customer and a linked CUSTOMERS profile row.",
      "The system confirms that the account was created and redirects the visitor to the login page.",
    ],
    alt: ["3a. One or more fields fail validation – the system redisplays the form with specific messages and stores nothing."],
    exc: ["4a. A database error occurs – the transaction is rolled back and the visitor is asked to try again; no partial account is created."],
    post: ["A new customer account exists with a salted password hash and a customer profile.", "The user can now log in."],
    rules: ["Email addresses are unique across all users.", "Passwords are never stored in plain text.", "A CUSTOMERS profile always accompanies a customer USERS row."],
    freq: "Low to medium – typically once per customer.",
  }),
  uc({
    id: "UC-02", name: "Browse and Filter Vehicles", actor: "Guest / Visitor or Customer",
    stakeholders: [
      "Visitor / Customer – wants to find a suitable vehicle quickly.",
      "Agency – wants its available fleet presented accurately.",
    ],
    pre: ["None – the catalogue is public."],
    trigger: "The user opens the Vehicles page.",
    mss: [
      "The user opens the vehicle listing.",
      "The system displays vehicles with brand, model, category, price per day, key specifications and current status.",
      "The user applies one or more filters (category, fuel type, transmission, maximum price per day, availability), an optional keyword, and a sort order.",
      "The system builds a parameterised query from only the supplied filters and returns the matching vehicles in the chosen order.",
      "The user selects a vehicle to open its detailed view.",
    ],
    alt: [
      "3a. No filter is chosen – all vehicles are listed.",
      "4a. No vehicle matches – the system shows an “no vehicles match those filters” message.",
    ],
    exc: ["*. The database is unavailable – the system shows an error page instead of a partial list."],
    post: ["None – the operation is read-only."],
    rules: ["Only the filters actually supplied are applied.", "Sort order is restricted to a safe, predefined allow-list of columns."],
    freq: "Very high – the most common interaction.",
  }),
  uc({
    id: "UC-03", name: "Book a Vehicle", actor: "Customer",
    stakeholders: [
      "Customer – wants the chosen vehicle reserved for specific dates at a clear, correct price.",
      "Agency – wants no overlapping bookings for a vehicle and a complete, auditable cost record.",
    ],
    pre: [
      "The customer is logged in.",
      "A vehicle has been selected.",
      "The vehicle’s status is not “Under Maintenance” or “Inactive”.",
    ],
    trigger: "The customer submits a pickup and return date-time for the selected vehicle.",
    mss: [
      "The customer enters pickup date-time, return date-time and any optional add-on amount.",
      "The system validates the period: the return is after the pickup and the pickup is not in the past.",
      "The system computes rental_days = ceil(hours ÷ 24) with a minimum of 1, rental_charge = rental_days × daily_rate, a long-rental discount (10% when rental_days ≥ 7), and tax (18% of the discounted charge plus add-ons); it displays the full breakdown together with the refundable security deposit and the amount payable now.",
      "The system checks availability inside a database transaction: it locks the vehicle row (SELECT … FOR UPDATE) and looks for any booking of that vehicle in status Pending, Approved or Active whose period overlaps the requested one.",
      "No overlapping booking is found, so the system inserts a BOOKINGS row with status Pending and the full price breakdown, creates an unsigned RENTAL_AGREEMENTS row, and – if the vehicle was Available – sets its status to Reserved.",
      "The system commits the transaction and takes the customer to the payment page.",
    ],
    alt: [
      "2a. The period is invalid – the system rejects the request with a message and creates no booking.",
      "4a. An overlapping booking exists – the system aborts the transaction, tells the customer the vehicle is already booked for that period, and creates no booking.",
      "5a. Re-checked under the row lock, the vehicle is Under Maintenance or Inactive – the transaction is aborted with a message.",
    ],
    exc: ["*. A database error at any step – the entire transaction is rolled back; no booking, agreement or status change persists."],
    post: [
      "A Pending booking and a linked unsigned rental agreement exist.",
      "The vehicle is Reserved if it had been Available.",
      "The cost breakdown is stored on the booking.",
    ],
    rules: [
      "No two bookings in Pending / Approved / Active may overlap for the same vehicle.",
      "Pricing follows the formula in Section 1.2; the computed amounts are snapshotted on the booking.",
      "The security deposit is separate from and additional to the rental total.",
      "The availability check and the insert must be atomic and safe under concurrent requests.",
    ],
    freq: "High – the core transaction of the system.",
  }),
  uc({
    id: "UC-04", name: "Make Payment (Deposit / Rental)", actor: "Customer",
    stakeholders: [
      "Customer – wants to confirm the booking by paying, with a receipt reference.",
      "Agency – wants payments recorded against the correct booking and never exceeding what is owed.",
    ],
    pre: [
      "The customer is logged in and owns the booking.",
      "The booking has a positive balance due and is not Cancelled, Rejected or Completed.",
    ],
    trigger: "The customer opens the payment page for a booking and submits an amount.",
    mss: [
      "The system shows the payable total (rental total + security deposit), the amount already paid and the balance due.",
      "The customer chooses a payment type (Deposit or Rental) and a method (Card, UPI, NetBanking, Cash or Wallet) and enters an amount.",
      "The system validates that the amount is greater than zero and does not exceed the outstanding balance.",
      "The system records a PAYMENTS row with status Success and a generated transaction reference (the payment is simulated – no external gateway is called).",
      "If the booking was Pending, the system moves it to Approved.",
      "The system shows the updated balance and the payment history.",
    ],
    alt: [
      "3a. The amount is not positive or exceeds the balance – the system shows a message and records nothing.",
      "6a. The balance reaches zero – the booking is now fully paid.",
    ],
    exc: ["*. A database error – the payment is not recorded and the customer is asked to retry."],
    post: [
      "A successful payment is recorded and the balance due is reduced.",
      "The booking is Approved if it had been Pending.",
    ],
    rules: [
      "A payment can never exceed the outstanding balance.",
      "Refunds are recorded as a separate payment type and are not initiated by this use case.",
      "All amounts reconcile against the booking’s stored breakdown.",
    ],
    freq: "High – at least once per booking.",
  }),
  uc({
    id: "UC-05", name: "Cancel Booking", actor: "Customer",
    stakeholders: [
      "Customer – wants to cancel and receive the refund they are entitled to.",
      "Agency – wants the vehicle freed and the refund computed strictly by policy.",
    ],
    pre: [
      "The customer is logged in and owns the booking.",
      "The booking status is Pending or Approved.",
    ],
    trigger: "The customer confirms cancellation of a booking.",
    mss: [
      "The customer requests cancellation of the booking.",
      "The system verifies ownership and that the booking is still cancellable.",
      "The system computes the net amount paid and the number of hours remaining until pickup.",
      "The system applies the cancellation policy: 48 hours or more before pickup gives a full refund; otherwise the refund is 50% of the amount paid.",
      "Inside a transaction the system sets the booking to Cancelled, records a Refund payment (if the refund is greater than zero) with a reference, and frees the vehicle (Reserved / Rented → Available) unless another live booking still needs it.",
      "The system confirms the cancellation and states the refund amount.",
    ],
    alt: ["4a. Nothing had been paid – no refund entry is created."],
    exc: [
      "2a. The requester is not the owner – access is denied.",
      "2b. The booking is already Completed, Cancelled or Rejected – the request is refused with a message.",
      "*. A database error – the transaction is rolled back and nothing changes.",
    ],
    post: [
      "The booking is Cancelled.",
      "A refund is recorded according to the policy.",
      "The vehicle is freed if no other Approved / Active booking needs it.",
    ],
    rules: ["The cancellation window (48 hours) and refund percentages (100% / 50%) are configuration values."],
    freq: "Low to medium.",
  }),
  uc({
    id: "UC-06", name: "Manage Vehicle Inventory", actor: "Administrator",
    stakeholders: [
      "Administrator – wants to keep the fleet record accurate.",
      "Agency – wants unique registrations, valid data and a traceable location history; wants booking history preserved.",
    ],
    pre: ["The administrator is authenticated with role = admin."],
    trigger: "The administrator opens fleet management.",
    mss: [
      "The administrator views the fleet list, optionally filtered by status.",
      "The administrator adds a vehicle by entering registration number, brand, model, category, manufacturing year, fuel type, transmission, seating capacity, price per day, security deposit, location, status and maintenance dates.",
      "The system validates the fields (enumerations, year range, non-negative amounts) and that the registration number is unique, then inserts the vehicle.",
      "The administrator may edit a vehicle, change its status, or update its location – a location update also appends a VEHICLE_LOCATIONS history row.",
      "The administrator may delete a vehicle that has no booking history.",
    ],
    alt: [
      "3a. Validation fails or the registration number already exists – the system shows a message and saves nothing.",
      "5a. The vehicle is referenced by bookings – deletion is refused and the administrator is advised to set the vehicle Inactive instead.",
    ],
    exc: ["*. A database error – the change is not applied."],
    post: [
      "The fleet record reflects the change.",
      "Location changes are recorded in the vehicle’s location history.",
    ],
    rules: [
      "Registration numbers are unique.",
      "A vehicle referenced by any booking cannot be hard-deleted.",
      "Vehicle status is limited to {Available, Reserved, Rented, Under Maintenance, Inactive}.",
    ],
    freq: "Medium.",
  }),
  uc({
    id: "UC-07", name: "Approve / Reject and Progress a Booking", actor: "Administrator",
    stakeholders: [
      "Administrator – wants to control which bookings are confirmed and to move them through their lifecycle.",
      "Customer – wants a timely decision on their request.",
      "Agency – wants vehicle status to stay consistent with booking status.",
    ],
    pre: [
      "The administrator is authenticated.",
      "A booking exists in a state that permits the chosen action.",
    ],
    trigger: "The administrator selects an action on a booking (approve, reject, start rental, complete or cancel).",
    mss: [
      "The administrator opens the bookings list or a booking’s detail page.",
      "The administrator chooses “Approve” for a Pending booking.",
      "Inside a transaction the system sets the booking to Approved and reserves the vehicle if it is still Available.",
      "Later the administrator chooses “Start rental”, so the booking becomes Active and the vehicle becomes Rented; then “Complete”, so the booking becomes Completed and the vehicle is freed unless another live booking needs it.",
    ],
    alt: [
      "2a. The administrator chooses “Reject” – the booking becomes Rejected and the vehicle is freed.",
      "2b. The administrator chooses “Cancel” on an Approved booking – the booking becomes Cancelled and the vehicle is freed.",
    ],
    exc: [
      "3a. The requested transition is not valid for the current status – it is refused with a message.",
      "*. A database error – the transaction is rolled back and neither booking nor vehicle changes.",
    ],
    post: [
      "The booking status is advanced.",
      "The vehicle status remains consistent with the booking lifecycle.",
    ],
    rules: [
      "Vehicle status transitions are derived from booking status.",
      "Before a vehicle is freed, the system checks for other Approved or Active bookings on it.",
    ],
    freq: "Medium to high.",
  }),
  uc({
    id: "UC-08", name: "Record Vehicle Maintenance", actor: "Administrator",
    stakeholders: [
      "Administrator – wants a complete service history and control over vehicle availability during service.",
      "Agency – wants vehicles under service to be unbookable and wants advance warning of due maintenance.",
    ],
    pre: ["The administrator is authenticated.", "The vehicle exists."],
    trigger: "The administrator submits a maintenance record for a vehicle.",
    mss: [
      "The administrator selects a vehicle and enters a description, the maintenance date, the cost, the next-due date and who performed the work.",
      "The system checks that a vehicle and a description are present.",
      "Inside a transaction the system inserts a MAINTENANCE row and updates the vehicle’s last and next maintenance dates.",
      "If “set under maintenance” was chosen, the system sets the vehicle’s status to Under Maintenance, making it unbookable.",
      "The system confirms and shows the updated service history and the upcoming-maintenance list.",
    ],
    alt: ["2a. The vehicle or description is missing – the system shows a message and saves nothing."],
    exc: ["*. A database error – the transaction is rolled back."],
    post: [
      "A new service-history entry exists.",
      "The vehicle’s maintenance dates, and possibly its status, are updated.",
    ],
    rules: [
      "A vehicle with status Under Maintenance cannot be booked.",
      "The next-due date feeds the 30-day upcoming-maintenance monitor on the administrator dashboard.",
    ],
    freq: "Medium.",
  }),
];

/* =========================================================================
   ASSEMBLE
   ========================================================================= */
const doc = new Document({
  styles: {
    default: {
      document: { run: { font: "Calibri", size: 22 } },
    },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 32, bold: true, color: "1B2333" }, paragraph: { spacing: { before: 320, after: 160 } } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 27, bold: true, color: ACCENT }, paragraph: { spacing: { before: 260, after: 140 } } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 24, bold: true, color: "1B2333" }, paragraph: { spacing: { before: 220, after: 120 } } },
    ],
  },
  sections: [
    {
      properties: {
        titlePage: true,
        page: { margin: { top: 1200, bottom: 1200, left: 1200, right: 1200 } },
      },
      headers: {
        first: new Header({ children: [new Paragraph({ children: [] })] }),
        default: new Header({
          children: [new Paragraph({ alignment: AlignmentType.RIGHT,
            border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: "C9D2E3", space: 4 } },
            children: [t("RentWheels  ·  UEI712 Software Engineering Project Report", { size: 16, color: "5A6478" })] })],
        }),
      },
      footers: {
        first: new Footer({ children: [new Paragraph({ children: [] })] }),
        default: new Footer({
          children: [new Paragraph({ alignment: AlignmentType.CENTER,
            children: [t("Page ", { size: 16, color: "5A6478" }),
              new TextRun({ children: [PageNumber.CURRENT], size: 16, color: "5A6478" }),
              t(" of ", { size: 16, color: "5A6478" }),
              new TextRun({ children: [PageNumber.TOTAL_PAGES], size: 16, color: "5A6478" })] })],
        }),
      },
      children: [
        ...titlePage,
        ...toc,
        ...phase1,
        ...phase2,
        ...templates.flat(),
      ],
    },
  ],
});

Packer.toBuffer(doc).then((buf) => {
  fs.writeFileSync(path.join(DIR, "report.docx"), buf);
  console.log("wrote report.docx  (" + buf.length + " bytes)");
});
