import os
import smtplib
import uuid
from email.mime.text import MIMEText
from functools import wraps

from flask import Flask, request, jsonify, render_template, send_from_directory, session
from flask_cors import CORS
from flask_mysqldb import MySQL
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

from config import Config
from db_setup import ensure_schema

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
ALLOWED_EXTENSIONS = frozenset(
    {"png", "jpg", "jpeg", "gif", "webp", "pdf", "doc", "docx"}
)

app = Flask(__name__)
app.config.from_object(Config)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

CORS(app, supports_credentials=True)
mysql = MySQL(app)

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

_schema_ready = False


@app.before_request
def _ensure_database_schema():
    global _schema_ready
    if _schema_ready:
        return
    ensure_schema(mysql)
    _schema_ready = True


def _hash_password(plain: str) -> str:
    return generate_password_hash(plain, method="pbkdf2:sha256", salt_length=24)


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            return jsonify({"message": "Authentication required"}), 401
        return fn(*args, **kwargs)

    return wrapper


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            return jsonify({"message": "Authentication required"}), 401
        if session.get("role") != "admin":
            return jsonify({"message": "Admin access required"}), 403
        return fn(*args, **kwargs)

    return wrapper


def allowed_file(filename: str) -> bool:
    if not filename or "." not in filename:
        return False
    return filename.rsplit(".", 1)[-1].lower() in ALLOWED_EXTENSIONS


def send_resolution_email(to_email: str, student_name: str, title: str, cid: int) -> None:
    server = app.config.get("MAIL_SERVER") or ""
    sender = app.config.get("MAIL_DEFAULT_SENDER") or app.config.get("MAIL_USERNAME")
    if not server or not sender:
        app.logger.info("Email not configured; skipping notify to %s", to_email)
        return

    subject = f"Complaint resolved: #{cid} — {title[:60]}"
    body = (
        f"Dear {student_name},\n\n"
        f"Your complaint #{cid} titled \"{title}\" has been marked as resolved or closed.\n"
        f"Please sign in to leave feedback on the portal.\n\n"
        f"— College Complaints Desk"
    )
    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = to_email

    try:
        if app.config.get("MAIL_USE_TLS"):
            smtp = smtplib.SMTP(server, app.config.get("MAIL_PORT", 587), timeout=20)
            smtp.ehlo()
            smtp.starttls()
            smtp.ehlo()
        else:
            smtp = smtplib.SMTP(server, app.config.get("MAIL_PORT", 25), timeout=20)
        user = app.config.get("MAIL_USERNAME")
        pwd = app.config.get("MAIL_PASSWORD")
        if user:
            smtp.login(user, pwd or "")
        smtp.sendmail(sender, [to_email], msg.as_string())
        smtp.quit()
    except Exception as exc:
        app.logger.warning("Failed to send email to %s: %s", to_email, exc)


# --------------------------- UI routes ---------------------------
@app.route("/", methods=["GET"])
def login_page():
    return render_template("index.html")


@app.route("/register.html", methods=["GET"])
def register_page():
    return render_template("register.html")


@app.route("/dashboard.html", methods=["GET"])
def dashboard_page():
    return render_template("dashboard.html")


@app.route("/admin.html", methods=["GET"])
def admin_page():
    return render_template("admin.html")


@app.route("/uploads/<path:filename>", methods=["GET"])
@login_required
def serve_upload(filename):
    safe = secure_filename(filename)
    if not safe or safe != filename:
        return jsonify({"message": "Invalid filename"}), 400
    if session.get("role") != "admin":
        cur = mysql.connection.cursor()
        cur.execute(
            "SELECT student_id FROM complaints WHERE attachment_path=%s LIMIT 1",
            (safe,),
        )
        row = cur.fetchone()
        cur.close()
        if not row or row[0] != session.get("user_id"):
            return jsonify({"message": "Forbidden"}), 403
    return send_from_directory(UPLOAD_FOLDER, safe)


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200


# --------------------------- Auth ---------------------------
def get_user_by_email(email):
    cur = mysql.connection.cursor()
    cur.execute(
        "SELECT id, name, email, password, role FROM users WHERE email=%s", (email,)
    )
    user = cur.fetchone()
    cur.close()
    return user


@app.route("/api/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip()
    password = data.get("password") or ""
    role = (data.get("role") or "student").strip().lower()
    consent = bool(data.get("consent"))

    if not name or not email or not password:
        return jsonify({"message": "All fields are required"}), 400
    if not consent:
        return jsonify({"message": "Privacy consent is required to register"}), 400
    if role not in {"student", "admin"}:
        return jsonify({"message": "Invalid role"}), 400
    if role == "admin":
        configured_code = app.config.get("ADMIN_INVITE_CODE") or ""
        provided_code = (data.get("admin_code") or "").strip()
        if not configured_code or provided_code != configured_code:
            return jsonify(
                {"message": "Admin registration requires a valid invite code"}
            ), 403
    if get_user_by_email(email):
        return jsonify({"message": "Email already registered"}), 409

    cur = mysql.connection.cursor()
    cur.execute(
        "INSERT INTO users (name, email, password, role) VALUES (%s, %s, %s, %s)",
        (name, email, _hash_password(password), role),
    )
    mysql.connection.commit()
    cur.close()
    return jsonify({"message": "User registered successfully"}), 201


@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip()
    password = data.get("password") or ""

    user = get_user_by_email(email)
    if not user:
        return jsonify({"message": "Invalid email or password"}), 401

    user_id, name, user_email, hashed_password, role = user
    if not check_password_hash(hashed_password, password):
        return jsonify({"message": "Invalid email or password"}), 401

    session.clear()
    session["user_id"] = user_id
    session["role"] = role
    session["name"] = name
    session["email"] = user_email

    return jsonify(
        {
            "message": "Login successful",
            "user": {"id": user_id, "name": name, "email": user_email, "role": role},
        }
    ), 200


@app.route("/api/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"message": "Logged out"}), 200


@app.route("/api/me", methods=["GET"])
@login_required
def current_user():
    return jsonify(
        {
            "id": session["user_id"],
            "name": session.get("name"),
            "email": session.get("email"),
            "role": session.get("role"),
        }
    ), 200


# --------------------------- Master data (categories, staff) ---------------------------
@app.route("/api/categories", methods=["GET"])
def list_categories():
    cur = mysql.connection.cursor()
    cur.execute(
        "SELECT id, category_name, department FROM categories ORDER BY category_name"
    )
    rows = cur.fetchall()
    cur.close()
    return jsonify(
        [{"id": r[0], "category_name": r[1], "department": r[2]} for r in rows]
    ), 200


@app.route("/api/staff", methods=["GET"])
@admin_required
def list_staff():
    cur = mysql.connection.cursor()
    cur.execute(
        "SELECT id, name, email, department, designation FROM staff ORDER BY name"
    )
    rows = cur.fetchall()
    cur.close()
    return jsonify(
        [
            {
                "id": r[0],
                "name": r[1],
                "email": r[2],
                "department": r[3],
                "designation": r[4],
            }
            for r in rows
        ]
    ), 200


# --------------------------- Complaints ---------------------------
def _parse_complaint_form():
    if request.content_type and "multipart/form-data" in request.content_type:
        student_id = request.form.get("student_id", type=int)
        category_id = request.form.get("category_id", type=int)
        title = (request.form.get("title") or "").strip()
        description = (request.form.get("description") or "").strip()
        priority = (request.form.get("priority") or "Medium").strip()
        upload = request.files.get("file")
        return student_id, category_id, title, description, priority, upload

    data = request.get_json(silent=True) or {}
    try:
        student_id = int(data.get("student_id")) if data.get("student_id") else None
        category_id = int(data.get("category_id")) if data.get("category_id") else None
    except (TypeError, ValueError):
        student_id, category_id = None, None
    title = (data.get("title") or "").strip()
    description = (data.get("description") or "").strip()
    priority = (data.get("priority") or "Medium").strip()
    return student_id, category_id, title, description, priority, None


@app.route("/api/complaints", methods=["POST"])
@login_required
def create_complaint():
    _, category_id, title, description, priority, upload = _parse_complaint_form()
    student_id = session["user_id"]

    if not student_id or not category_id or not title or not description:
        return jsonify({"message": "Title, category, and description are required"}), 400

    if priority not in {"Low", "Medium", "High", "Urgent"}:
        priority = "Medium"

    attachment_path = attachment_original = None
    if upload and upload.filename:
        if not allowed_file(upload.filename):
            return jsonify({"message": "File type not allowed"}), 400
        ext = upload.filename.rsplit(".", 1)[-1].lower()
        stored = f"{uuid.uuid4().hex}.{ext}"
        upload.save(os.path.join(UPLOAD_FOLDER, secure_filename(stored)))
        attachment_path = stored
        attachment_original = upload.filename[:240]

    cur = mysql.connection.cursor()
    cur.execute("SELECT id FROM categories WHERE id=%s", (category_id,))
    if not cur.fetchone():
        cur.close()
        return jsonify({"message": "Invalid category"}), 400

    cur.execute(
        """
        INSERT INTO complaints
        (student_id, category_id, title, description, priority,
         attachment_path, attachment_original)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """,
        (
            student_id,
            category_id,
            title,
            description,
            priority,
            attachment_path,
            attachment_original,
        ),
    )
    mysql.connection.commit()
    new_id = cur.lastrowid
    cur.close()
    return jsonify({"message": "Complaint submitted successfully", "id": new_id}), 201


def _complaint_select_student():
    return """
        SELECT c.id, c.title, cat.category_name, cat.department, c.description,
               c.priority, c.status, c.attachment_path, c.attachment_original,
               c.created_at,
               (SELECT COUNT(*) FROM complaint_support s WHERE s.complaint_id = c.id),
               (SELECT rating FROM feedback f WHERE f.complaint_id = c.id)
        FROM complaints c
        JOIN categories cat ON c.category_id = cat.id
    """


def _map_student_complaint(row):
    return {
        "id": row[0],
        "title": row[1],
        "category": row[2],
        "department": row[3],
        "description": row[4],
        "priority": row[5],
        "status": row[6],
        "attachment_path": row[7],
        "attachment_original": row[8],
        "created_at": str(row[9]),
        "support_count": int(row[10] or 0),
        "feedback_rating": row[11],
    }


@app.route("/api/complaints/student/<int:student_id>", methods=["GET"])
@login_required
def get_student_complaints(student_id):
    if session.get("role") != "admin" and session.get("user_id") != student_id:
        return jsonify({"message": "Forbidden"}), 403
    cur = mysql.connection.cursor()
    cur.execute(
        _complaint_select_student()
        + " WHERE c.student_id = %s ORDER BY c.created_at DESC",
        (student_id,),
    )
    rows = cur.fetchall()
    cur.close()
    return jsonify([_map_student_complaint(r) for r in rows]), 200


@app.route("/api/complaints", methods=["GET"])
@admin_required
def get_all_complaints():
    category = (request.args.get("category") or "").strip()
    student_name = (request.args.get("student_name") or "").strip()
    status = (request.args.get("status") or "").strip()
    priority = (request.args.get("priority") or "").strip()

    conditions = ["1=1"]
    params = []
    if category:
        conditions.append("cat.category_name LIKE %s")
        params.append(f"%{category}%")
    if student_name:
        conditions.append("u.name LIKE %s")
        params.append(f"%{student_name}%")
    if status:
        conditions.append("c.status = %s")
        params.append(status)
    if priority:
        conditions.append("c.priority = %s")
        params.append(priority)

    cur = mysql.connection.cursor()
    cur.execute(
        f"""
        SELECT c.id, u.name, c.title, cat.category_name, cat.department,
               c.description, c.priority, c.status,
               c.attachment_path, c.attachment_original, c.created_at,
               (SELECT COUNT(*) FROM complaint_support s WHERE s.complaint_id = c.id),
               (SELECT st.name FROM staff_assignments sa
                JOIN staff st ON sa.assigned_to = st.id
                WHERE sa.complaint_id = c.id
                ORDER BY sa.assigned_at DESC LIMIT 1),
               (SELECT rating FROM feedback f WHERE f.complaint_id = c.id)
        FROM complaints c
        JOIN users u ON c.student_id = u.id
        JOIN categories cat ON c.category_id = cat.id
        WHERE {" AND ".join(conditions)}
        ORDER BY c.created_at DESC
        """,
        tuple(params),
    )
    rows = cur.fetchall()
    cur.close()

    return jsonify(
        [
            {
                "id": r[0],
                "student_name": r[1],
                "title": r[2],
                "category": r[3],
                "department": r[4],
                "description": r[5],
                "priority": r[6],
                "status": r[7],
                "attachment_path": r[8],
                "attachment_original": r[9],
                "created_at": str(r[10]),
                "support_count": int(r[11] or 0),
                "assigned_staff": r[12],
                "feedback_rating": r[13],
            }
            for r in rows
        ]
    ), 200


@app.route("/api/complaints/browse", methods=["GET"])
@login_required
def browse_complaints():
    sid = session["user_id"]

    cur = mysql.connection.cursor()
    cur.execute(
        """
        SELECT c.id, c.title, cat.category_name, c.description, c.priority, c.status,
               c.created_at,
               (SELECT COUNT(*) FROM complaint_support s WHERE s.complaint_id = c.id),
               (SELECT COUNT(*) FROM complaint_support s
                WHERE s.complaint_id = c.id AND s.user_id = %s)
        FROM complaints c
        JOIN categories cat ON c.category_id = cat.id
        WHERE c.student_id <> %s
          AND c.status IN ('Submitted', 'In Progress')
        ORDER BY (SELECT COUNT(*) FROM complaint_support s2 WHERE s2.complaint_id = c.id) DESC,
                 c.created_at DESC
        LIMIT 80
        """,
        (sid, sid),
    )
    rows = cur.fetchall()
    cur.close()

    items = []
    for row in rows:
        desc = row[3] or ""
        if len(desc) > 160:
            desc = desc[:157] + "..."
        items.append(
            {
                "id": row[0],
                "title": row[1],
                "category": row[2],
                "description_preview": desc,
                "priority": row[4],
                "status": row[5],
                "created_at": str(row[6]),
                "support_count": int(row[7] or 0),
                "user_has_supported": bool(row[8]),
            }
        )
    return jsonify(items), 200


@app.route("/api/complaints/<int:complaint_id>/support", methods=["POST"])
@login_required
def add_support(complaint_id):
    user_id = session["user_id"]

    cur = mysql.connection.cursor()
    cur.execute("SELECT student_id FROM complaints WHERE id=%s", (complaint_id,))
    row = cur.fetchone()
    if not row:
        cur.close()
        return jsonify({"message": "Complaint not found"}), 404
    if row[0] == user_id:
        cur.close()
        return jsonify({"message": "You cannot support your own complaint"}), 400

    cur.execute(
        "INSERT IGNORE INTO complaint_support (complaint_id, user_id) VALUES (%s, %s)",
        (complaint_id, user_id),
    )
    mysql.connection.commit()
    if cur.rowcount == 0:
        cur.close()
        return jsonify({"message": "Already supported this complaint"}), 409

    cur.execute(
        "SELECT COUNT(*) FROM complaint_support WHERE complaint_id=%s", (complaint_id,)
    )
    cnt = cur.fetchone()[0]
    cur.close()
    return jsonify({"message": "Support recorded", "support_count": int(cnt)}), 201


@app.route("/api/complaints/<int:complaint_id>/status", methods=["PUT"])
@admin_required
def update_status(complaint_id):
    data = request.get_json(silent=True) or {}
    status = data.get("status")
    changed_by = session["user_id"]

    allowed = ["Submitted", "In Progress", "Resolved", "Closed"]
    if status not in allowed:
        return jsonify({"message": "Invalid status"}), 400

    cur = mysql.connection.cursor()
    cur.execute(
        """
        SELECT c.status, c.title, u.email, u.name
        FROM complaints c
        JOIN users u ON c.student_id = u.id
        WHERE c.id=%s
        """,
        (complaint_id,),
    )
    row = cur.fetchone()
    if not row:
        cur.close()
        return jsonify({"message": "Complaint not found"}), 404

    old_status, title, student_email, student_name = row

    cur.execute(
        "UPDATE complaints SET status=%s WHERE id=%s", (status, complaint_id)
    )
    if old_status != status:
        cur.execute(
            """
            INSERT INTO complaint_status_history
            (complaint_id, old_status, new_status, changed_by)
            VALUES (%s, %s, %s, %s)
            """,
            (complaint_id, old_status, status, changed_by),
        )
    mysql.connection.commit()
    cur.close()

    if status in {"Resolved", "Closed"} and old_status not in {"Resolved", "Closed"}:
        send_resolution_email(student_email, student_name, title, complaint_id)

    return jsonify({"message": "Status updated successfully"}), 200


@app.route("/api/complaints/<int:complaint_id>/assign", methods=["POST"])
@admin_required
def assign_staff(complaint_id):
    data = request.get_json(silent=True) or {}
    try:
        staff_id = int(data.get("staff_id"))
    except (TypeError, ValueError):
        return jsonify({"message": "staff_id required"}), 400
    assigned_by = session["user_id"]

    cur = mysql.connection.cursor()
    cur.execute("SELECT id FROM complaints WHERE id=%s", (complaint_id,))
    if not cur.fetchone():
        cur.close()
        return jsonify({"message": "Complaint not found"}), 404
    cur.execute("SELECT id FROM staff WHERE id=%s", (staff_id,))
    if not cur.fetchone():
        cur.close()
        return jsonify({"message": "Staff not found"}), 404

    cur.execute(
        """
        INSERT INTO staff_assignments (complaint_id, assigned_to, assigned_by)
        VALUES (%s, %s, %s)
        """,
        (complaint_id, staff_id, assigned_by),
    )
    mysql.connection.commit()
    cur.execute(
        "SELECT name, designation FROM staff WHERE id=%s", (staff_id,)
    )
    st = cur.fetchone()
    cur.close()
    return jsonify(
        {
            "message": f"Assigned to {st[0]} ({st[1]})",
            "staff_name": st[0],
        }
    ), 201


@app.route("/api/complaints/<int:complaint_id>/history", methods=["GET"])
@login_required
def complaint_history(complaint_id):
    cur = mysql.connection.cursor()
    if session.get("role") != "admin":
        cur.execute("SELECT student_id FROM complaints WHERE id=%s", (complaint_id,))
        owner = cur.fetchone()
        if not owner or owner[0] != session.get("user_id"):
            cur.close()
            return jsonify({"message": "Forbidden"}), 403
    cur.execute(
        """
        SELECT h.old_status, h.new_status, u.name, h.changed_at
        FROM complaint_status_history h
        JOIN users u ON h.changed_by = u.id
        WHERE h.complaint_id = %s
        ORDER BY h.changed_at DESC
        """,
        (complaint_id,),
    )
    rows = cur.fetchall()
    cur.close()
    return jsonify(
        [
            {
                "old_status": r[0],
                "new_status": r[1],
                "changed_by": r[2],
                "changed_at": str(r[3]),
            }
            for r in rows
        ]
    ), 200


@app.route("/api/complaints/<int:complaint_id>/feedback", methods=["POST"])
@login_required
def submit_feedback(complaint_id):
    data = request.get_json(silent=True) or {}
    student_id = session["user_id"]
    try:
        rating = int(data.get("rating"))
    except (TypeError, ValueError):
        return jsonify({"message": "rating (1-5) required"}), 400

    if rating < 1 or rating > 5:
        return jsonify({"message": "Rating must be between 1 and 5"}), 400

    comments = (data.get("comments") or "").strip()

    cur = mysql.connection.cursor()
    cur.execute(
        "SELECT student_id, status FROM complaints WHERE id=%s", (complaint_id,)
    )
    row = cur.fetchone()
    if not row:
        cur.close()
        return jsonify({"message": "Complaint not found"}), 404
    if row[0] != student_id:
        cur.close()
        return jsonify({"message": "Only the complaint owner can leave feedback"}), 403
    if row[1] not in ("Resolved", "Closed"):
        cur.close()
        return jsonify({"message": "Feedback allowed only after resolution"}), 400

    try:
        cur.execute(
            """
            INSERT INTO feedback (complaint_id, student_id, comments, rating)
            VALUES (%s, %s, %s, %s)
            """,
            (complaint_id, student_id, comments or None, rating),
        )
        mysql.connection.commit()
    except Exception:
        mysql.connection.rollback()
        cur.close()
        return jsonify({"message": "Feedback already submitted for this complaint"}), 409

    cur.close()
    return jsonify({"message": "Thank you for your feedback"}), 201


# --------------------------- Analytics ---------------------------
@app.route("/api/analytics/overview", methods=["GET"])
@admin_required
def analytics_overview():
    cur = mysql.connection.cursor()
    cur.execute("SELECT COUNT(*) FROM complaints")
    total = cur.fetchone()[0]
    cur.execute(
        "SELECT COUNT(*) FROM complaints WHERE status IN ('Resolved','Closed')"
    )
    resolved = cur.fetchone()[0]
    cur.execute(
        "SELECT COUNT(*) FROM complaints WHERE status IN ('Submitted','In Progress')"
    )
    pending = cur.fetchone()[0]
    cur.execute("SELECT status, COUNT(*) FROM complaints GROUP BY status")
    by_status = {str(r[0]): int(r[1]) for r in cur.fetchall()}
    cur.close()
    return jsonify(
        {
            "total": int(total),
            "resolved": int(resolved),
            "pending": int(pending),
            "by_status": by_status,
        }
    ), 200


@app.route("/api/analytics/by-category", methods=["GET"])
@admin_required
def analytics_by_category():
    cur = mysql.connection.cursor()
    cur.execute(
        """
        SELECT cat.category_name, COUNT(*) AS cnt
        FROM complaints c
        JOIN categories cat ON c.category_id = cat.id
        GROUP BY cat.id, cat.category_name
        ORDER BY cnt DESC
        LIMIT 20
        """
    )
    rows = cur.fetchall()
    cur.close()
    return jsonify(
        {"labels": [r[0] for r in rows], "values": [int(r[1]) for r in rows]}
    ), 200


if __name__ == "__main__":
    debug_mode = os.getenv("FLASK_DEBUG", "false").lower() in ("1", "true", "yes")
    port = int(os.getenv("PORT", "5000"))
    app.run(debug=debug_mode, port=port)
