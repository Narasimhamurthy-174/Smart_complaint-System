"""Ensure MySQL schema matches the 8-table ER diagram (idempotent)."""


def _column_exists(cur, table, column):
    cur.execute(
        """
        SELECT COUNT(*) FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = %s AND COLUMN_NAME = %s
        """,
        (table, column),
    )
    return cur.fetchone()[0] > 0


def _table_exists(cur, table):
    cur.execute(
        """
        SELECT COUNT(*) FROM information_schema.TABLES
        WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = %s
        """,
        (table,),
    )
    return cur.fetchone()[0] > 0


def ensure_schema(mysql):
    """Create / upgrade tables and seed master data."""
    cur = mysql.connection.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            email VARCHAR(120) UNIQUE NOT NULL,
            password VARCHAR(255) NOT NULL,
            role ENUM('student', 'admin') DEFAULT 'student',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS categories (
            id INT AUTO_INCREMENT PRIMARY KEY,
            category_name VARCHAR(100) UNIQUE NOT NULL,
            department VARCHAR(100) NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS staff (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            email VARCHAR(120) UNIQUE NOT NULL,
            department VARCHAR(100) NOT NULL,
            designation VARCHAR(100) NOT NULL
        )
        """
    )

    if not _table_exists(cur, "complaints"):
        cur.execute(
            """
            CREATE TABLE complaints (
                id INT AUTO_INCREMENT PRIMARY KEY,
                student_id INT NOT NULL,
                category_id INT NOT NULL,
                title VARCHAR(150) NOT NULL,
                description TEXT NOT NULL,
                attachment_path VARCHAR(255) NULL,
                attachment_original VARCHAR(255) NULL,
                priority ENUM('Low', 'Medium', 'High', 'Urgent') DEFAULT 'Medium',
                status ENUM('Submitted', 'In Progress', 'Resolved', 'Closed') DEFAULT 'Submitted',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE RESTRICT
            )
            """
        )
    else:
        if not _column_exists(cur, "complaints", "category_id"):
            if _column_exists(cur, "complaints", "category"):
                cur.execute(
                    "ALTER TABLE complaints ADD COLUMN category_id INT NULL AFTER student_id"
                )
                cur.execute(
                    """
                    INSERT IGNORE INTO categories (category_name, department)
                    SELECT DISTINCT TRIM(category), 'General' FROM complaints
                    WHERE category IS NOT NULL AND TRIM(category) <> ''
                    """
                )
                cur.execute(
                    """
                    UPDATE complaints c
                    JOIN categories cat ON cat.category_name = TRIM(c.category)
                    SET c.category_id = cat.id
                    WHERE c.category_id IS NULL
                    """
                )
                cur.execute(
                    """
                    UPDATE complaints SET category_id = (SELECT id FROM categories LIMIT 1)
                    WHERE category_id IS NULL
                    """
                )
                cur.execute("ALTER TABLE complaints MODIFY category_id INT NOT NULL")
                try:
                    cur.execute("ALTER TABLE complaints DROP COLUMN category")
                except Exception:
                    pass
            else:
                cur.execute(
                    "ALTER TABLE complaints ADD COLUMN category_id INT NULL AFTER student_id"
                )
                cur.execute(
                    """
                    UPDATE complaints SET category_id = (SELECT id FROM categories LIMIT 1)
                    WHERE category_id IS NULL
                    """
                )
                cur.execute("ALTER TABLE complaints MODIFY category_id INT NOT NULL")

        for col, ddl in [
            ("priority", "ADD COLUMN priority ENUM('Low','Medium','High','Urgent') DEFAULT 'Medium'"),
            ("attachment_path", "ADD COLUMN attachment_path VARCHAR(255) NULL"),
            ("attachment_original", "ADD COLUMN attachment_original VARCHAR(255) NULL"),
        ]:
            if not _column_exists(cur, "complaints", col):
                try:
                    cur.execute(f"ALTER TABLE complaints {ddl}")
                except Exception:
                    pass

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS staff_assignments (
            id INT AUTO_INCREMENT PRIMARY KEY,
            complaint_id INT NOT NULL,
            assigned_to INT NOT NULL,
            assigned_by INT NOT NULL,
            assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (complaint_id) REFERENCES complaints(id) ON DELETE CASCADE,
            FOREIGN KEY (assigned_to) REFERENCES staff(id) ON DELETE CASCADE,
            FOREIGN KEY (assigned_by) REFERENCES users(id) ON DELETE CASCADE
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS complaint_support (
            id INT AUTO_INCREMENT PRIMARY KEY,
            complaint_id INT NOT NULL,
            user_id INT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE KEY uniq_complaint_user (complaint_id, user_id),
            FOREIGN KEY (complaint_id) REFERENCES complaints(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS complaint_status_history (
            id INT AUTO_INCREMENT PRIMARY KEY,
            complaint_id INT NOT NULL,
            old_status ENUM('Submitted', 'In Progress', 'Resolved', 'Closed') NOT NULL,
            new_status ENUM('Submitted', 'In Progress', 'Resolved', 'Closed') NOT NULL,
            changed_by INT NOT NULL,
            changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (complaint_id) REFERENCES complaints(id) ON DELETE CASCADE,
            FOREIGN KEY (changed_by) REFERENCES users(id) ON DELETE CASCADE
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS feedback (
            id INT AUTO_INCREMENT PRIMARY KEY,
            complaint_id INT NOT NULL UNIQUE,
            student_id INT NOT NULL,
            comments TEXT NULL,
            rating INT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (complaint_id) REFERENCES complaints(id) ON DELETE CASCADE,
            FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE
        )
        """
    )

    seeds = [
        ("Hostel", "Hostel Administration"),
        ("Canteen", "Food Services"),
        ("IT", "IT Department"),
        ("Transport", "Transport Office"),
        ("Academics", "Academic Affairs"),
    ]
    for name, dept in seeds:
        cur.execute(
            "INSERT IGNORE INTO categories (category_name, department) VALUES (%s, %s)",
            (name, dept),
        )

    staff_seeds = [
        ("Raj Kumar", "raj.kumar@college.edu", "IT Department", "System Administrator"),
        ("Priya Sharma", "priya@college.edu", "Hostel Administration", "Warden"),
        ("Amit Patel", "amit@college.edu", "Food Services", "Supervisor"),
        ("Sneha Reddy", "sneha@college.edu", "Transport Office", "Transport Coordinator"),
    ]
    for row in staff_seeds:
        cur.execute(
            """
            INSERT IGNORE INTO staff (name, email, department, designation)
            VALUES (%s, %s, %s, %s)
            """,
            row,
        )

    mysql.connection.commit()
    cur.close()
