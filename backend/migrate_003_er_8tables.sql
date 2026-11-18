-- Migrate from 3-table schema to 8-table ER diagram
-- Run in MySQL Workbench. Skip statements that error if already applied.

USE smart_complaint_db;

-- New master tables
CREATE TABLE IF NOT EXISTS categories (
    id INT AUTO_INCREMENT PRIMARY KEY,
    category_name VARCHAR(100) UNIQUE NOT NULL,
    department VARCHAR(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS staff (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(120) UNIQUE NOT NULL,
    department VARCHAR(100) NOT NULL,
    designation VARCHAR(100) NOT NULL
);

INSERT IGNORE INTO categories (category_name, department) VALUES
('Hostel', 'Hostel Administration'),
('Canteen', 'Food Services'),
('IT', 'IT Department'),
('Transport', 'Transport Office'),
('Academics', 'Academic Affairs');

INSERT IGNORE INTO staff (name, email, department, designation) VALUES
('Raj Kumar', 'raj.kumar@college.edu', 'IT Department', 'System Administrator'),
('Priya Sharma', 'priya@college.edu', 'Hostel Administration', 'Warden'),
('Amit Patel', 'amit@college.edu', 'Food Services', 'Supervisor'),
('Sneha Reddy', 'sneha@college.edu', 'Transport Office', 'Transport Coordinator');

-- Add category_id if complaints still has text category column
-- (Run each block; ignore errors if column already exists)

ALTER TABLE complaints ADD COLUMN category_id INT NULL AFTER student_id;

-- Map old text categories to categories table
INSERT IGNORE INTO categories (category_name, department)
SELECT DISTINCT TRIM(category), 'General' FROM complaints
WHERE category IS NOT NULL AND TRIM(category) <> '';

UPDATE complaints c
JOIN categories cat ON cat.category_name = TRIM(c.category)
SET c.category_id = cat.id
WHERE c.category_id IS NULL AND c.category IS NOT NULL;

UPDATE complaints SET category_id = (SELECT id FROM categories LIMIT 1)
WHERE category_id IS NULL;

ALTER TABLE complaints MODIFY category_id INT NOT NULL;

ALTER TABLE complaints ADD CONSTRAINT fk_complaints_category
  FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE RESTRICT;

ALTER TABLE complaints DROP COLUMN category;

-- New relationship tables
CREATE TABLE IF NOT EXISTS staff_assignments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    complaint_id INT NOT NULL,
    assigned_to INT NOT NULL,
    assigned_by INT NOT NULL,
    assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (complaint_id) REFERENCES complaints(id) ON DELETE CASCADE,
    FOREIGN KEY (assigned_to) REFERENCES staff(id) ON DELETE CASCADE,
    FOREIGN KEY (assigned_by) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS complaint_status_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    complaint_id INT NOT NULL,
    old_status ENUM('Submitted', 'In Progress', 'Resolved', 'Closed') NOT NULL,
    new_status ENUM('Submitted', 'In Progress', 'Resolved', 'Closed') NOT NULL,
    changed_by INT NOT NULL,
    changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (complaint_id) REFERENCES complaints(id) ON DELETE CASCADE,
    FOREIGN KEY (changed_by) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS feedback (
    id INT AUTO_INCREMENT PRIMARY KEY,
    complaint_id INT NOT NULL UNIQUE,
    student_id INT NOT NULL,
    comments TEXT NULL,
    rating INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (complaint_id) REFERENCES complaints(id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT chk_rating CHECK (rating BETWEEN 1 AND 5)
);
