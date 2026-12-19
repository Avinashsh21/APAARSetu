-- APAARSetu MySQL 8 schema (generated from SQLAlchemy models by backend/tools).
CREATE DATABASE IF NOT EXISTS apaarsetu CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE apaarsetu;

CREATE TABLE academic_years (
	label VARCHAR(10) NOT NULL, 
	id INTEGER NOT NULL AUTO_INCREMENT, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (label)
);

CREATE TABLE institutions (
	aicte_id VARCHAR(30) NOT NULL, 
	name VARCHAR(200) NOT NULL, 
	state VARCHAR(60) NOT NULL, 
	district VARCHAR(60) NOT NULL, 
	address VARCHAR(300), 
	inst_type VARCHAR(60) NOT NULL, 
	approval_status VARCHAR(20) NOT NULL, 
	is_active BOOL NOT NULL, 
	flagged BOOL NOT NULL, 
	flag_reason VARCHAR(300), 
	contact_email VARCHAR(190), 
	contact_phone VARCHAR(20), 
	admin_name VARCHAR(150), 
	id INTEGER NOT NULL AUTO_INCREMENT, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (aicte_id)
);

CREATE TABLE roles (
	name VARCHAR(30) NOT NULL, 
	id INTEGER NOT NULL AUTO_INCREMENT, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name)
);

CREATE TABLE institution_intake (
	institution_id INTEGER NOT NULL, 
	academic_year_id INTEGER NOT NULL, 
	course VARCHAR(60) NOT NULL, 
	branch VARCHAR(80) NOT NULL, 
	approved_intake INTEGER NOT NULL, 
	supernumerary_seats INTEGER NOT NULL, 
	id INTEGER NOT NULL AUTO_INCREMENT, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (institution_id, academic_year_id, course, branch), 
	FOREIGN KEY(institution_id) REFERENCES institutions (id), 
	FOREIGN KEY(academic_year_id) REFERENCES academic_years (id)
);

CREATE TABLE users (
	email VARCHAR(190) NOT NULL, 
	mobile VARCHAR(15), 
	password_hash VARCHAR(200) NOT NULL, 
	full_name VARCHAR(150) NOT NULL, 
	role_id INTEGER NOT NULL, 
	is_active BOOL NOT NULL, 
	reset_token_hash VARCHAR(100), 
	reset_expires DATETIME, 
	last_login_at DATETIME, 
	id INTEGER NOT NULL AUTO_INCREMENT, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (mobile), 
	FOREIGN KEY(role_id) REFERENCES roles (id)
);

CREATE TABLE anomaly_alerts (
	institution_id INTEGER NOT NULL, 
	academic_year_id INTEGER NOT NULL, 
	anomaly_type VARCHAR(40) NOT NULL, 
	scope VARCHAR(80) NOT NULL, 
	severity VARCHAR(10) NOT NULL, 
	explanation VARCHAR(500) NOT NULL, 
	review_status VARCHAR(20) NOT NULL, 
	reviewed_by INTEGER, 
	review_note VARCHAR(300), 
	id INTEGER NOT NULL AUTO_INCREMENT, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (institution_id, academic_year_id, anomaly_type, scope), 
	FOREIGN KEY(institution_id) REFERENCES institutions (id), 
	FOREIGN KEY(academic_year_id) REFERENCES academic_years (id), 
	FOREIGN KEY(reviewed_by) REFERENCES users (id)
);

CREATE TABLE audit_logs (
	user_id INTEGER, 
	user_role VARCHAR(20), 
	action VARCHAR(60) NOT NULL, 
	entity VARCHAR(40), 
	entity_id INTEGER, 
	detail VARCHAR(400), 
	ip_address VARCHAR(45), 
	id INTEGER NOT NULL AUTO_INCREMENT, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE TABLE external_verification_logs (
	requester_id INTEGER, 
	requester_role VARCHAR(20), 
	reference VARCHAR(30) NOT NULL, 
	outcome VARCHAR(30) NOT NULL, 
	ip_address VARCHAR(45), 
	id INTEGER NOT NULL AUTO_INCREMENT, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(requester_id) REFERENCES users (id)
);

CREATE TABLE institution_admins (
	user_id INTEGER NOT NULL, 
	institution_id INTEGER NOT NULL, 
	id INTEGER NOT NULL AUTO_INCREMENT, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (id), 
	FOREIGN KEY(institution_id) REFERENCES institutions (id)
);

CREATE TABLE institution_submissions (
	institution_id INTEGER NOT NULL, 
	submitted_by INTEGER NOT NULL, 
	total_records INTEGER, 
	submitted_records INTEGER, 
	held_back_records INTEGER, 
	status VARCHAR(20) NOT NULL, 
	id INTEGER NOT NULL AUTO_INCREMENT, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(institution_id) REFERENCES institutions (id), 
	FOREIGN KEY(submitted_by) REFERENCES users (id)
);

CREATE TABLE notifications (
	user_id INTEGER NOT NULL, 
	title VARCHAR(150) NOT NULL, 
	body VARCHAR(400), 
	is_read BOOL NOT NULL, 
	id INTEGER NOT NULL AUTO_INCREMENT, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE TABLE student_consents (
	user_id INTEGER NOT NULL, 
	version VARCHAR(10) NOT NULL, 
	purpose VARCHAR(300) NOT NULL, 
	status VARCHAR(12) NOT NULL, 
	ip_address VARCHAR(45), 
	id INTEGER NOT NULL AUTO_INCREMENT, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE TABLE students (
	user_id INTEGER, 
	apaar_id VARCHAR(20), 
	full_name VARCHAR(150) NOT NULL, 
	dob DATE, 
	gender VARCHAR(20), 
	email VARCHAR(190), 
	mobile VARCHAR(15), 
	apaar_status VARCHAR(20) NOT NULL, 
	id INTEGER NOT NULL AUTO_INCREMENT, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE TABLE student_academic_records (
	student_id INTEGER NOT NULL, 
	institution_id INTEGER NOT NULL, 
	academic_year_id INTEGER NOT NULL, 
	student_code VARCHAR(40) NOT NULL, 
	course VARCHAR(60) NOT NULL, 
	branch VARCHAR(80) NOT NULL, 
	admission_year INTEGER NOT NULL, 
	semester INTEGER, 
	admission_date DATE, 
	admission_category VARCHAR(30) NOT NULL, 
	nri_category VARCHAR(40), 
	oci_status BOOL NOT NULL, 
	fn_status BOOL NOT NULL, 
	enrollment_status VARCHAR(20) NOT NULL, 
	verification_status VARCHAR(20) NOT NULL, 
	validation_status VARCHAR(10) NOT NULL, 
	submission_status VARCHAR(10) NOT NULL, 
	id INTEGER NOT NULL AUTO_INCREMENT, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (institution_id, student_code), 
	UNIQUE (student_id, institution_id), 
	FOREIGN KEY(student_id) REFERENCES students (id), 
	FOREIGN KEY(institution_id) REFERENCES institutions (id), 
	FOREIGN KEY(academic_year_id) REFERENCES academic_years (id)
);

CREATE TABLE certificate_records (
	record_id INTEGER NOT NULL, 
	reference VARCHAR(30) NOT NULL, 
	issued_by INTEGER NOT NULL, 
	kind VARCHAR(20), 
	id INTEGER NOT NULL AUTO_INCREMENT, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(record_id) REFERENCES student_academic_records (id), 
	UNIQUE (reference), 
	FOREIGN KEY(issued_by) REFERENCES users (id)
);

CREATE TABLE correction_requests (
	student_id INTEGER NOT NULL, 
	record_id INTEGER NOT NULL, 
	institution_id INTEGER NOT NULL, 
	field_name VARCHAR(60) NOT NULL, 
	requested_value VARCHAR(200) NOT NULL, 
	reason VARCHAR(400), 
	status VARCHAR(12) NOT NULL, 
	resolution_note VARCHAR(300), 
	resolved_by INTEGER, 
	id INTEGER NOT NULL AUTO_INCREMENT, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(student_id) REFERENCES students (id), 
	FOREIGN KEY(record_id) REFERENCES student_academic_records (id), 
	FOREIGN KEY(institution_id) REFERENCES institutions (id), 
	FOREIGN KEY(resolved_by) REFERENCES users (id)
);

CREATE TABLE duplicate_matches (
	record_a_id INTEGER NOT NULL, 
	record_b_id INTEGER NOT NULL, 
	match_type VARCHAR(40) NOT NULL, 
	confidence FLOAT, 
	status VARCHAR(20) NOT NULL, 
	reviewed_by INTEGER, 
	review_note VARCHAR(300), 
	id INTEGER NOT NULL AUTO_INCREMENT, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (record_a_id, record_b_id, match_type), 
	FOREIGN KEY(record_a_id) REFERENCES student_academic_records (id), 
	FOREIGN KEY(record_b_id) REFERENCES student_academic_records (id), 
	FOREIGN KEY(reviewed_by) REFERENCES users (id)
);

CREATE TABLE validation_results (
	institution_id INTEGER NOT NULL, 
	record_id INTEGER, 
	rule VARCHAR(40) NOT NULL, 
	category VARCHAR(30) NOT NULL, 
	severity VARCHAR(10) NOT NULL, 
	reason VARCHAR(400) NOT NULL, 
	recommended_action VARCHAR(300) NOT NULL, 
	id INTEGER NOT NULL AUTO_INCREMENT, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(institution_id) REFERENCES institutions (id), 
	FOREIGN KEY(record_id) REFERENCES student_academic_records (id)
);

CREATE TABLE verification_requests (
	requester_id INTEGER NOT NULL, 
	requester_role VARCHAR(20) NOT NULL, 
	student_id INTEGER, 
	record_id INTEGER, 
	kind VARCHAR(20) NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	reason VARCHAR(300), 
	id INTEGER NOT NULL AUTO_INCREMENT, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(requester_id) REFERENCES users (id), 
	FOREIGN KEY(student_id) REFERENCES students (id), 
	FOREIGN KEY(record_id) REFERENCES student_academic_records (id)
);
