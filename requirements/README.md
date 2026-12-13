# Requirements Specification — Smart Complaint System

## 1. Problem Statement
Campus issues across hostels, canteens, IT services, transport, and academic facilities are often reported informally via paper registers, emails, or messaging groups. This leads to duplicate complaints, lack of status visibility for students, missing accountability for staff assignments, and no structured audit trail or analytics for college administrators.

## 2. Objectives
- Provide a centralized web portal for students to submit, categorize, prioritize, and attach evidence to campus complaints.
- Allow students to view and upvote existing open complaints from peers ("Same issue — support") to reduce duplicates and highlight high-impact issues.
- Enable administrators to filter complaints, assign staff members, update complaint lifecycle statuses (`Submitted -> In Progress -> Resolved -> Closed`), and maintain an immutable status history log.
- Collect post-resolution student feedback (`1–5` rating and comments) and display live status/category analytics charts.
- Enforce role-based access control, hashed credentials, privacy consent, and optional SMTP resolution notifications.

## 3. Scope
- **In Scope**: Student/Admin registration (admin gated by invite code) and session login, complaint submission with file upload (`<= 16 MB`), duplicate-reduction support voting, admin filtering, staff assignment, status transition history, post-resolution feedback, Chart.js analytics dashboard, and optional SMTP resolution email alerts.
- **Out of Scope**: Native mobile apps, SMS/WhatsApp push notifications, automated AI ticket routing, and multi-campus tenancy.

## 4. Stakeholders
- **Students**: Submit complaints, upload evidence, track status, support existing open issues, and submit resolution ratings.
- **College Administrators**: Triage complaints, filter queues, assign staff, update resolution statuses, and monitor analytics.
- **Departmental Staff**: Receive assigned complaints across Hostel, Canteen, IT, Transport, and Academic departments.
- **Development Team (`000`) & Course Coordinator (`000`)**: Design, implement, verify, and evaluate the system.

## 5. Functional Requirements
- **FR1 (User Registration & Consent)**: Register users with name, unique email, PBKDF2-SHA256 hashed password, explicit privacy consent, and role (`student` by default; `admin` requires `ADMIN_INVITE_CODE`).
- **FR2 (Session Authentication)**: Authenticate via `/api/login` using HTTP-only session cookies and redirect by role (`/dashboard.html` or `/admin.html`).
- **FR3 (Complaint Submission)**: Authenticated students submit title, category (`category_id`), priority (`Low`, `Medium`, `High`, `Urgent`), description, and optional file attachment (`.png`, `.jpg`, `.jpeg`, `.gif`, `.webp`, `.pdf`, `.doc`, `.docx`).
- **FR4 (Duplicate Reduction / Peer Support)**: Students browse open (`Submitted`, `In Progress`) complaints from other students and cast one unique support vote per complaint (`complaint_support`).
- **FR5 (Admin Filtering & Staff Assignment)**: Admins filter complaints by category, student name, status, or priority and record staff assignments (`staff_assignments`).
- **FR6 (Status Lifecycle & Audit Trail)**: Admins update status (`Submitted`, `In Progress`, `Resolved`, `Closed`), logging `(old_status, new_status, changed_by, changed_at)` into `complaint_status_history` and triggering optional SMTP email when resolved/closed.
- **FR7 (Feedback & Analytics)**: Complaint owners submit one `1–5` rating and comment after resolution; admins view overview counters and status/category charts.

## 6. Non-Functional Requirements
- **NFR1 (Security)**: PBKDF2-SHA256 password hashing, HTTP-only `SameSite=Lax` session cookies, parameterized SQL queries, sanitized upload filenames (`secure_filename` + UUID storage), role-restricted APIs and upload downloads, and environment-based secrets.
- **NFR2 (Usability & Accessibility)**: Responsive layout, semantic form labels, `aria-live` status feedback, and clear error responses.
- **NFR3 (Reliability & Maintainability)**: Idempotent database schema setup (`db_setup.py`), modular separation between `config.py`, `db_setup.py`, `app.py`, `templates/`, and `static/`.
- **NFR4 (Performance)**: Upload size capped at `16 MB` (`MAX_UPLOAD_MB`); browse endpoint capped at top 80 open issues ordered by support count and recency.

## 7. Assumptions
- MySQL Server is running and the target database (`smart_complaint_db`) has been initialized.
- Users access the portal using modern web browsers with JavaScript enabled.
- Internet connectivity is available when loading Chart.js from `cdn.jsdelivr.net` on the admin analytics view (core admin operations still function offline).
- SMTP credentials are supplied via environment variables when email notifications are required.
