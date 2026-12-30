-- PathoInsight MySQL 8 schema reference. The SQLAlchemy ORM creates equivalent tables automatically.
CREATE DATABASE IF NOT EXISTS pathology_lab CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE pathology_lab;

CREATE TABLE IF NOT EXISTS users (
 id INT AUTO_INCREMENT PRIMARY KEY, full_name VARCHAR(120) NOT NULL, email VARCHAR(190) NOT NULL UNIQUE,
 password_hash VARCHAR(300) NOT NULL, role VARCHAR(30) NOT NULL, active BOOLEAN NOT NULL DEFAULT TRUE,
 created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, INDEX idx_users_role(role)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS patients (
 id INT AUTO_INCREMENT PRIMARY KEY, patient_code VARCHAR(30) NOT NULL UNIQUE, full_name VARCHAR(150) NOT NULL,
 dob DATE NULL, gender VARCHAR(30) DEFAULT 'Prefer not to say', phone VARCHAR(30) DEFAULT '', email VARCHAR(190) DEFAULT '',
 address VARCHAR(300) DEFAULT '', created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, active BOOLEAN NOT NULL DEFAULT TRUE,
 INDEX idx_patient_name(full_name), INDEX idx_patient_created(created_at)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS doctors (
 id INT AUTO_INCREMENT PRIMARY KEY, full_name VARCHAR(150) NOT NULL, specialty VARCHAR(120) DEFAULT 'General Medicine',
 phone VARCHAR(30) DEFAULT '', email VARCHAR(190) DEFAULT NULL UNIQUE, license_number VARCHAR(80) DEFAULT '', active BOOLEAN NOT NULL DEFAULT TRUE,
 INDEX idx_doctor_name(full_name)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS tests (
 id INT AUTO_INCREMENT PRIMARY KEY, code VARCHAR(30) NOT NULL UNIQUE, name VARCHAR(150) NOT NULL, category VARCHAR(100) DEFAULT 'General',
 price DOUBLE NOT NULL DEFAULT 0, turnaround_hours INT NOT NULL DEFAULT 24,
 reference_range VARCHAR(250) DEFAULT 'Configure with authorized laboratory personnel', unit VARCHAR(40) DEFAULT '',
 active BOOLEAN NOT NULL DEFAULT TRUE, INDEX idx_test_name(name)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS bookings (
 id INT AUTO_INCREMENT PRIMARY KEY, booking_code VARCHAR(35) NOT NULL UNIQUE,
 patient_id INT NOT NULL, doctor_id INT NULL, booked_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 status VARCHAR(30) NOT NULL DEFAULT 'Booked', priority VARCHAR(20) NOT NULL DEFAULT 'Routine', notes TEXT,
 INDEX idx_booking_patient(patient_id), INDEX idx_booking_doctor(doctor_id), INDEX idx_booking_date(booked_at), INDEX idx_booking_status(status),
 CONSTRAINT fk_booking_patient FOREIGN KEY(patient_id) REFERENCES patients(id) ON DELETE RESTRICT,
 CONSTRAINT fk_booking_doctor FOREIGN KEY(doctor_id) REFERENCES doctors(id) ON DELETE SET NULL
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS booking_details (
 id INT AUTO_INCREMENT PRIMARY KEY, booking_id INT NOT NULL, test_id INT NOT NULL, price DOUBLE NOT NULL,
 UNIQUE KEY uq_booking_test(booking_id,test_id), INDEX idx_detail_test(test_id),
 CONSTRAINT fk_detail_booking FOREIGN KEY(booking_id) REFERENCES bookings(id) ON DELETE CASCADE,
 CONSTRAINT fk_detail_test FOREIGN KEY(test_id) REFERENCES tests(id) ON DELETE RESTRICT
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS samples (
 id INT AUTO_INCREMENT PRIMARY KEY, sample_code VARCHAR(35) NOT NULL UNIQUE, booking_id INT NOT NULL UNIQUE,
 collected_at DATETIME NULL, processed_at DATETIME NULL, status VARCHAR(30) NOT NULL DEFAULT 'Collected',
 rejection_reason VARCHAR(300) DEFAULT '', specimen_type VARCHAR(80) DEFAULT 'Blood', INDEX idx_sample_status(status),
 CONSTRAINT fk_sample_booking FOREIGN KEY(booking_id) REFERENCES bookings(id) ON DELETE CASCADE
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS test_results (
 id INT AUTO_INCREMENT PRIMARY KEY, booking_detail_id INT NOT NULL UNIQUE, result_value VARCHAR(250) NOT NULL,
 unit VARCHAR(60) DEFAULT '', reference_range VARCHAR(250) DEFAULT '', flag VARCHAR(30) DEFAULT 'Pending review',
 verified_by VARCHAR(150) DEFAULT '', verified_at DATETIME NULL, entered_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, comments TEXT,
 CONSTRAINT fk_result_detail FOREIGN KEY(booking_detail_id) REFERENCES booking_details(id) ON DELETE CASCADE
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS reports (
 id INT AUTO_INCREMENT PRIMARY KEY, booking_id INT NOT NULL UNIQUE, report_status VARCHAR(30) NOT NULL DEFAULT 'Pending',
 delivery_status VARCHAR(30) NOT NULL DEFAULT 'Not delivered', generated_at DATETIME NULL, delivered_at DATETIME NULL, pdf_path VARCHAR(500) DEFAULT '',
 CONSTRAINT fk_report_booking FOREIGN KEY(booking_id) REFERENCES bookings(id) ON DELETE CASCADE
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS billing (
 id INT AUTO_INCREMENT PRIMARY KEY, invoice_code VARCHAR(35) NOT NULL UNIQUE, booking_id INT NOT NULL UNIQUE,
 subtotal DOUBLE NOT NULL, discount DOUBLE NOT NULL DEFAULT 0, total DOUBLE NOT NULL, paid_amount DOUBLE NOT NULL DEFAULT 0,
 status VARCHAR(30) NOT NULL DEFAULT 'Pending', created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, INDEX idx_billing_status(status),
 CONSTRAINT fk_billing_booking FOREIGN KEY(booking_id) REFERENCES bookings(id) ON DELETE CASCADE
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS payments (
 id INT AUTO_INCREMENT PRIMARY KEY, billing_id INT NOT NULL, amount DOUBLE NOT NULL, method VARCHAR(40) DEFAULT 'Cash',
 reference VARCHAR(100) DEFAULT '', paid_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, INDEX idx_payment_billing(billing_id),
 CONSTRAINT fk_payment_billing FOREIGN KEY(billing_id) REFERENCES billing(id) ON DELETE CASCADE
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS audit_logs (
 id INT AUTO_INCREMENT PRIMARY KEY, user_id INT NULL, action VARCHAR(100) NOT NULL, entity VARCHAR(80) DEFAULT '',
 entity_id VARCHAR(80) DEFAULT '', detail TEXT, created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, INDEX idx_audit_created(created_at),
 CONSTRAINT fk_audit_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB;
