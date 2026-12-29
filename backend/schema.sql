-- MySQL 8+ DDL Schema for Scholarship Circular Parser & Eligibility System
-- Usage: mysql -u root -p < schema.sql

CREATE DATABASE IF NOT EXISTS scholarship_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE scholarship_db;

CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  full_name VARCHAR(120) NOT NULL,
  email VARCHAR(190) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role ENUM('student', 'admin') NOT NULL DEFAULT 'student',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS student_profiles (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL UNIQUE,
  dob DATE NULL,
  gender VARCHAR(32) NULL,
  category VARCHAR(40) NULL,
  state VARCHAR(80) NULL,
  disability_status BOOLEAN NULL DEFAULT FALSE,
  annual_family_income DECIMAL(12, 2) NULL,
  education_level VARCHAR(50) NULL,
  course VARCHAR(120) NULL,
  year_of_study INT NULL,
  institution_type VARCHAR(30) NULL,
  marks_percentage DECIMAL(5, 2) NULL,
  hosteller BOOLEAN NULL,
  is_first_gen BOOLEAN NULL,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_profile_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS circulars (
  id INT AUTO_INCREMENT PRIMARY KEY,
  uploaded_by INT NULL,
  title VARCHAR(255) NOT NULL,
  source_type ENUM('pdf', 'url', 'text') NOT NULL DEFAULT 'pdf',
  file_name VARCHAR(255) NULL,
  source_url TEXT NULL,
  file_hash VARCHAR(64) NULL,
  raw_text LONGTEXT NOT NULL,
  page_count INT NOT NULL DEFAULT 1,
  extraction_method VARCHAR(40) NOT NULL DEFAULT 'groq',
  status ENUM('processed', 'needs_review', 'published', 'failed') NOT NULL DEFAULT 'processed',
  error_message TEXT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_circulars_hash (file_hash),
  CONSTRAINT fk_circular_user FOREIGN KEY (uploaded_by) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS scholarships (
  id INT AUTO_INCREMENT PRIMARY KEY,
  circular_id INT NULL,
  name VARCHAR(255) NOT NULL,
  provider VARCHAR(255) NOT NULL DEFAULT 'Unknown Provider',
  provider_type VARCHAR(50) NOT NULL DEFAULT 'government',
  description TEXT NULL,
  amount_min DECIMAL(12, 2) NULL,
  amount_max DECIMAL(12, 2) NULL,
  amount_text VARCHAR(255) NULL,
  last_date DATE NULL,
  last_date_raw VARCHAR(120) NULL,
  apply_url TEXT NULL,
  application_steps JSON NULL,
  verification_status ENUM('auto_verified', 'needs_review', 'published') NOT NULL DEFAULT 'published',
  extraction_confidence DECIMAL(4, 3) NOT NULL DEFAULT 0.800,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_scholarships_last_date (last_date),
  CONSTRAINT fk_scholarship_circular FOREIGN KEY (circular_id) REFERENCES circulars(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS eligibility_rules (
  id INT AUTO_INCREMENT PRIMARY KEY,
  scholarship_id INT NOT NULL,
  group_id VARCHAR(40) NOT NULL DEFAULT 'default',
  field VARCHAR(80) NOT NULL,
  operator VARCHAR(30) NOT NULL,
  value_json JSON NOT NULL,
  is_mandatory BOOLEAN NOT NULL DEFAULT TRUE,
  is_soft_preference BOOLEAN NOT NULL DEFAULT FALSE,
  description VARCHAR(500) NOT NULL,
  raw_quote TEXT NULL,
  source_page INT NULL,
  confidence DECIMAL(4, 3) NOT NULL DEFAULT 0.800,
  CONSTRAINT fk_rule_scholarship FOREIGN KEY (scholarship_id) REFERENCES scholarships(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS required_documents (
  id INT AUTO_INCREMENT PRIMARY KEY,
  scholarship_id INT NOT NULL,
  doc_name VARCHAR(200) NOT NULL,
  is_mandatory BOOLEAN NOT NULL DEFAULT TRUE,
  notes VARCHAR(400) NULL,
  raw_quote TEXT NULL,
  source_page INT NULL,
  CONSTRAINT fk_doc_scholarship FOREIGN KEY (scholarship_id) REFERENCES scholarships(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS student_applications (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  scholarship_id INT NOT NULL,
  status ENUM('saved', 'in_progress', 'submitted', 'awarded') NOT NULL DEFAULT 'saved',
  notes TEXT NULL,
  reminder_enabled BOOLEAN NOT NULL DEFAULT TRUE,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_user_scholarship (user_id, scholarship_id),
  CONSTRAINT fk_app_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_app_scholarship FOREIGN KEY (scholarship_id) REFERENCES scholarships(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS checklist_progress (
  id INT AUTO_INCREMENT PRIMARY KEY,
  application_id INT NOT NULL,
  document_id INT NOT NULL,
  is_ready BOOLEAN NOT NULL DEFAULT FALSE,
  checked_at DATETIME NULL,
  UNIQUE KEY uq_app_doc (application_id, document_id),
  CONSTRAINT fk_check_app FOREIGN KEY (application_id) REFERENCES student_applications(id) ON DELETE CASCADE,
  CONSTRAINT fk_check_doc FOREIGN KEY (document_id) REFERENCES required_documents(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS notifications (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  scholarship_id INT NULL,
  type VARCHAR(50) NOT NULL,
  title VARCHAR(255) NOT NULL,
  message TEXT NOT NULL,
  is_read BOOLEAN NOT NULL DEFAULT FALSE,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_notif_user_read (user_id, is_read),
  CONSTRAINT fk_notif_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_notif_scholarship FOREIGN KEY (scholarship_id) REFERENCES scholarships(id) ON DELETE SET NULL
) ENGINE=InnoDB;
