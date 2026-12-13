# Smart Complaint System

A Flask + MySQL web application for managing college campus complaints. Students can register, sign in, submit complaints with priority levels and file attachments, support existing open complaints from other students to reduce duplicates, and rate resolved complaints. Admins can filter complaints, assign staff members, update statuses with an audit trail, view live analytics charts, and optionally send resolution emails.

- **Course**: Software Engineering and Project Management (BCS501)
- **Team Members**: `000` (replace with teammate names, USNs, and roles)
- **Project Board**: `000` (add Trello / OpenProject / GitHub Projects URL)

---

## 1. Folder & File Structure

```text
Smart_complaint-System/
├── .gitignore                        # Ignores __pycache__, *.pyc, .venv, .env, uploaded test files
├── requirements.txt                  # Root copy of Python dependencies
├── TODO.md                           # Project task checklist
├── requirements/                     # CCA Stage 1: problem statement, stakeholders, FR/NFR
├── planning/                         # CCA Stage 3: WBS, schedule, risks, board placeholder
├── diagrams/                         # CCA Stage 4: process model, DFD 0/1/2, sequence, architecture
├── report/                           # CCA Stage 7: formatted final CCA report
├── presentation/                     # CCA Stage 7: presentation outline / slides
└── backend/
    ├── app.py                        # Main Flask server: UI routes, REST APIs, uploads, SMTP email
    ├── config.py                     # App config (MySQL, SECRET_KEY, upload limit, optional SMTP)
    ├── db_setup.py                   # Idempotent schema creator/upgrader & seed data (runs on first request)
    ├── init_db.sql                   # Full 8-table MySQL schema + database creation + seed data
    ├── migrate_002_features.sql      # Legacy SQL migration (priority, attachments, complaint_support)
    ├── migrate_003_er_8tables.sql    # Legacy SQL migration (3-table schema -> 8-table ER schema)
    ├── requirements.txt              # Backend copy of Python dependencies (same as root)
    ├── templates/                    # HTML pages rendered by Flask
    │   ├── index.html                # Login page (/)
    │   ├── register.html             # Registration page (/register.html)
    │   ├── dashboard.html            # Student portal (/dashboard.html)
    │   └── admin.html                # Admin console with Chart.js analytics (/admin.html)
    ├── static/                       # Client-side assets served at /static/*
    │   ├── script.js                 # Frontend logic: API calls, DOM rendering, localStorage auth, charts
    │   └── style.css                 # Shared styling across all 4 pages
    ├── uploads/                      # Uploaded complaint attachments (UUID filenames)
    └── __pycache__/                  # Python bytecode cache (auto-generated)
```

### What Each Area Does

- **Root (`requirements.txt`, `TODO.md`)**
  - `requirements.txt`: Lists `Flask==3.0.3`, `Flask-Cors==4.0.1`, `Flask-MySQLdb==2.0.0`, and `Werkzeug==3.0.3`.
  - `TODO.md`: Historical task notes; the Flask UI routes and `/static/*` paths listed there are already implemented.
- **`backend/app.py`**:
  - Serves the 4 HTML templates (`/`, `/register.html`, `/dashboard.html`, `/admin.html`) and uploaded files (`/uploads/<filename>`).
  - Exposes `/api/*` endpoints for health check, auth (`/api/register`, `/api/login`), master data (`/api/categories`, `/api/staff`), complaints CRUD/browse/support/assign/status/history/feedback, and analytics (`/api/analytics/overview`, `/api/analytics/by-category`).
  - Uses `@app.before_request` to invoke `ensure_schema(mysql)` once per server startup.
- **`backend/config.py`**:
  - Reads environment variables (`SECRET_KEY`, `MYSQL_HOST`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DB`, `MAX_UPLOAD_MB`, `MAIL_SERVER`, `MAIL_PORT`, `MAIL_USE_TLS`, `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_DEFAULT_SENDER`) with fallback defaults.
- **`backend/db_setup.py` & `backend/*.sql`**:
  - Defines and seeds the 8-table relational schema:
    1. `users` (`student` / `admin`, PBKDF2-SHA256 hashed passwords)
    2. `categories` (seeded: `Hostel`, `Canteen`, `IT`, `Transport`, `Academics`)
    3. `staff` (seeded: 4 default staff members across departments)
    4. `complaints` (references `users` and `categories`, stores priority, status, optional attachment metadata)
    5. `staff_assignments` (tracks staff assigned to complaints and which admin assigned them)
    6. `complaint_support` (unique `(complaint_id, user_id)` upvotes so students can back existing issues)
    7. `complaint_status_history` (audit log of `old_status` -> `new_status`, `changed_by`, timestamp)
    8. `feedback` (one rating `1–5` + optional comments per resolved/closed complaint)
  - `migrate_002_features.sql` and `migrate_003_er_8tables.sql` are older manual Workbench migration scripts kept for upgrading legacy databases; `db_setup.py` handles schema creation/upgrades automatically at runtime once the database exists.
- **`backend/templates/` & `backend/static/`**:
  - Plain HTML + CSS + vanilla JS (`script.js`).
  - `admin.html` loads Chart.js `4.4.1` from `cdn.jsdelivr.net` for the status doughnut chart and category bar chart.
- **`backend/uploads/`**:
  - Stores uploaded attachments (`.png`, `.jpg`, `.jpeg`, `.gif`, `.webp`, `.pdf`, `.doc`, `.docx`) renamed to `<uuid>.<ext>`.

---

## 2. How to Run the Project

### Prerequisites

- **Python 3.10+** (tested on Windows; repo includes a Python 3.14 `.pyc` file)
- **MySQL Server** running locally (or reachable over the network)
- Note for `Flask-MySQLdb`: it installs `mysqlclient`, which on Windows normally installs a prebuilt wheel, or on Linux/macOS may require `pkg-config` and MySQL/MariaDB C client development headers.

### Step 1: Create the MySQL Database

`db_setup.py` creates tables inside `MYSQL_DB`, **but it does not create the database itself**. Run `backend/init_db.sql` in MySQL Workbench or the MySQL CLI (or create the empty database first):

```sql
CREATE DATABASE IF NOT EXISTS smart_complaint_db;
```

Or run the full script:

```bash
mysql -u root -p < backend/init_db.sql
```

### Step 2: Create a Virtual Environment & Install Dependencies

From the project root (`Smart_complaint-System/`):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

*(On macOS/Linux: `source .venv/bin/activate`)*

### Step 3: Configure Environment Variables

Set your MySQL credentials (recommended instead of editing `backend/config.py`):

```powershell
$env:MYSQL_HOST = "localhost"
$env:MYSQL_USER = "root"
$env:MYSQL_PASSWORD = "your_mysql_password"
$env:MYSQL_DB = "smart_complaint_db"
$env:SECRET_KEY = "replace-with-a-random-secret"
$env:ADMIN_INVITE_CODE = "your_admin_invite_code"
```

*(Note: `ADMIN_INVITE_CODE` is required if anyone registers an `Admin` account from `/register.html`. Set `$env:FLASK_DEBUG = "1"` only for local development.)*

Optional SMTP variables (only needed if you want email notifications when complaints are marked `Resolved` or `Closed`):

```powershell
$env:MAIL_SERVER = "smtp.example.com"
$env:MAIL_PORT = "587"
$env:MAIL_USE_TLS = "true"
$env:MAIL_USERNAME = "your_email@example.com"
$env:MAIL_PASSWORD = "your_app_password"
$env:MAIL_DEFAULT_SENDER = "your_email@example.com"
```

### Step 4: Start the Flask Server

Run from the `backend/` folder:

```powershell
cd backend
python app.py
```

The server starts on `http://127.0.0.1:5000/` in debug mode.

### Step 5: Verify It Works

1. Open `http://127.0.0.1:5000/` in your browser.
2. Click **Check server connection** (calls `GET /api/health` -> `{"status": "ok"}`).
3. Click **Create an account** (`/register.html`) to register a `Student` account and/or an `Admin` account, then sign in.

---

## 3. What Changes Will Affect This Project

Keep these couplings in mind when editing the codebase:

### A. Database & Configuration Changes

- **DB password & admin invite code (`backend/config.py`)**: `MYSQL_PASSWORD` defaults to `""` (empty) and `ADMIN_INVITE_CODE` defaults to `""`; configure both via environment variables before running. If `MYSQL_DB` does not exist in MySQL, every route will fail on `@app.before_request` (`ensure_schema`).
- **Schema changes (`backend/db_setup.py` vs `backend/init_db.sql`)**:
  - `app.py` caches schema readiness in `_schema_ready = True` per process, so changes to `db_setup.py` only run after restarting Flask.
  - Because `db_setup.py` uses `CREATE TABLE IF NOT EXISTS`, adding/renaming columns on an already-created table requires an explicit `ALTER TABLE` check in `db_setup.py` (and matching updates in `init_db.sql`).
  - Changing `ENUM` values (`role`, `priority`, `status`) affects SQL queries in `app.py`, `<select>` options in `templates/*.html`, and badge/chart logic in `static/script.js`.
  - Note: `init_db.sql` defines `CONSTRAINT chk_rating CHECK (rating BETWEEN 1 AND 5)` on `feedback`, while `db_setup.py` relies on API validation in `app.py`.

### B. Backend API & File Upload Changes (`backend/app.py`)

- **Route paths & JSON keys**: `backend/static/script.js` builds requests against `${window.location.origin}/api` and expects exact keys (e.g., `user.id`, `user.role`, `category_name`, `support_count`, `assigned_staff`, `feedback_rating`, `by_status`). Renaming any route or JSON field requires updating `script.js`.
- **UI routes (`/`, `/register.html`, `/dashboard.html`, `/admin.html`)**: Redirects in `script.js` (`window.location.href = "/"`, `"/dashboard.html"`, `"/admin.html"`) and `<a href>` links in templates depend on these exact paths.
- **Attachments (`UPLOAD_FOLDER`, `ALLOWED_EXTENSIONS`, `MAX_UPLOAD_MB`)**:
  - Deleting files in `backend/uploads/` breaks attachment links for existing rows in `complaints`.
  - Changing `ALLOWED_EXTENSIONS` in `app.py` should also be reflected in the `accept="..."` attribute in `backend/templates/dashboard.html`.
- **Auth & Permissions model**: Login sets an HTTP-only Flask `session` cookie (`user_id`, `role`, `name`, `email`) alongside browser `localStorage` for UI routing, and protected endpoints verify `session["user_id"]` / `session["role"]` (including `/uploads/<filename>`). Changing session keys or switching to JWT requires updating both `backend/app.py` and `backend/static/script.js`.

### C. Frontend Templates, JS & CSS Changes

- **DOM IDs & inline handlers**: `templates/*.html` use inline `onload="..."` / `onclick="..."` handlers and fixed `id` attributes (`loginEmail`, `complaintList`, `campusComplaintList`, `allComplaintList`, `chartStatus`, `chartCategory`, etc.) referenced directly by `backend/static/script.js`. Renaming either side will break the page.
- **Browser caching of `script.js`**: Templates load `/static/script.js?v=5`. When modifying `script.js`, bump the `?v=` query parameter or tell teammates to hard-refresh (`Ctrl+F5`).
- **External CDN dependency**: `backend/templates/admin.html` loads Chart.js from `https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js`. Without internet access, charts will not render (the rest of the admin page still works).

### D. Dependencies & Repo Hygiene Before Sharing

- **Duplicate `requirements.txt`**: Both `/requirements.txt` and `/backend/requirements.txt` exist. Keep them in sync if you add packages.
- **Git hygiene**: `.gitignore` excludes `.venv/`, `__pycache__/`, `*.pyc`, `.env`, and `backend/uploads/*` (keeping `.gitkeep`). Note that the initial commit `56e1243` had a previous local DB password in git history — rotate your local password or rewrite history before pushing publicly.
