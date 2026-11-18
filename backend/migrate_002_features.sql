-- Run once on existing smart_complaint_db (skip lines that error if already applied)

USE smart_complaint_db;

ALTER TABLE complaints
  ADD COLUMN priority ENUM('Low', 'Medium', 'High', 'Urgent') DEFAULT 'Medium' AFTER description;

ALTER TABLE complaints
  ADD COLUMN attachment_path VARCHAR(255) NULL AFTER status;

ALTER TABLE complaints
  ADD COLUMN attachment_original VARCHAR(255) NULL AFTER attachment_path;

CREATE TABLE IF NOT EXISTS complaint_support (
    id INT AUTO_INCREMENT PRIMARY KEY,
    complaint_id INT NOT NULL,
    user_id INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uniq_complaint_user (complaint_id, user_id),
    FOREIGN KEY (complaint_id) REFERENCES complaints(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
