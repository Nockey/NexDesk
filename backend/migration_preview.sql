CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> d09977bbb695

CREATE TABLE daily_metrics (
    metric_id INTEGER NOT NULL AUTO_INCREMENT, 
    metric_date DATE NOT NULL, 
    total_tickets_created INTEGER NOT NULL, 
    total_tickets_resolved INTEGER NOT NULL, 
    total_tickets_closed INTEGER NOT NULL, 
    tickets_reopened INTEGER NOT NULL, 
    sla_compliance_rate FLOAT NOT NULL, 
    avg_first_response_hours FLOAT NOT NULL, 
    avg_resolution_hours FLOAT NOT NULL, 
    avg_customer_satisfaction FLOAT NOT NULL, 
    total_feedback_received INTEGER NOT NULL, 
    critical_tickets INTEGER NOT NULL, 
    high_priority_tickets INTEGER NOT NULL, 
    calculated_at DATETIME NOT NULL, 
    PRIMARY KEY (metric_id)
);

CREATE UNIQUE INDEX ix_daily_metrics_metric_date ON daily_metrics (metric_date);

CREATE TABLE issue_categories (
    category_id INTEGER NOT NULL AUTO_INCREMENT, 
    category_name VARCHAR(50) NOT NULL, 
    description VARCHAR(255), 
    icon VARCHAR(50), 
    display_order INTEGER NOT NULL, 
    is_active BOOL NOT NULL, 
    created_at DATETIME NOT NULL, 
    is_deleted BOOL NOT NULL, 
    deleted_at DATETIME, 
    PRIMARY KEY (category_id)
);

CREATE UNIQUE INDEX ix_issue_categories_category_name ON issue_categories (category_name);

CREATE INDEX ix_issue_categories_is_active ON issue_categories (is_active);

CREATE INDEX ix_issue_categories_is_deleted ON issue_categories (is_deleted);

CREATE TABLE login_attempts (
    attempt_id INTEGER NOT NULL AUTO_INCREMENT, 
    email VARCHAR(255) NOT NULL, 
    ip_address VARCHAR(45) NOT NULL, 
    success BOOL NOT NULL, 
    failure_reason VARCHAR(100), 
    attempted_at DATETIME NOT NULL, 
    user_agent VARCHAR(500), 
    PRIMARY KEY (attempt_id)
);

CREATE INDEX ix_login_attempts_attempted_at ON login_attempts (attempted_at);

CREATE INDEX ix_login_attempts_email ON login_attempts (email);

CREATE INDEX ix_login_attempts_ip_address ON login_attempts (ip_address);

CREATE INDEX ix_login_attempts_success ON login_attempts (success);

CREATE TABLE sla_rules (
    sla_id INTEGER NOT NULL AUTO_INCREMENT, 
    name VARCHAR(100) NOT NULL, 
    priority ENUM('low','medium','high','critical'), 
    response_time_hours INTEGER NOT NULL, 
    resolution_time_hours INTEGER NOT NULL, 
    business_hours_only BOOL NOT NULL, 
    business_start_hour INTEGER NOT NULL, 
    business_end_hour INTEGER NOT NULL, 
    business_days VARCHAR(255) NOT NULL, 
    is_active BOOL NOT NULL, 
    created_at DATETIME NOT NULL, 
    PRIMARY KEY (sla_id), 
    UNIQUE (name)
);

CREATE INDEX ix_sla_rules_is_active ON sla_rules (is_active);

CREATE INDEX ix_sla_rules_priority ON sla_rules (priority);

CREATE TABLE tags (
    tag_id INTEGER NOT NULL AUTO_INCREMENT, 
    name VARCHAR(50) NOT NULL, 
    slug VARCHAR(50) NOT NULL, 
    color VARCHAR(7) NOT NULL, 
    description VARCHAR(200), 
    is_system BOOL NOT NULL, 
    usage_count INTEGER NOT NULL, 
    created_at DATETIME NOT NULL, 
    is_active BOOL NOT NULL, 
    PRIMARY KEY (tag_id)
);

CREATE INDEX ix_tags_is_active ON tags (is_active);

CREATE UNIQUE INDEX ix_tags_name ON tags (name);

CREATE UNIQUE INDEX ix_tags_slug ON tags (slug);

CREATE INDEX ix_tags_usage_count ON tags (usage_count);

CREATE TABLE users (
    user_id INTEGER NOT NULL AUTO_INCREMENT, 
    name VARCHAR(100) NOT NULL, 
    email VARCHAR(255) NOT NULL, 
    password_hash VARCHAR(512) NOT NULL, 
    `role` ENUM('customer','agent','engineer','manager','admin') NOT NULL, 
    contact_number VARCHAR(20), 
    location VARCHAR(100), 
    department VARCHAR(100), 
    email_verified BOOL NOT NULL, 
    verification_token VARCHAR(64), 
    verification_token_expires DATETIME, 
    account_locked BOOL NOT NULL, 
    locked_until DATETIME, 
    failed_login_attempts INTEGER NOT NULL, 
    last_failed_login DATETIME, 
    password_reset_token VARCHAR(64), 
    password_reset_expires DATETIME, 
    last_password_change DATETIME, 
    two_factor_enabled BOOL NOT NULL, 
    two_factor_secret VARCHAR(32), 
    created_at DATETIME NOT NULL, 
    updated_at DATETIME NOT NULL, 
    last_login_at DATETIME, 
    is_deleted BOOL NOT NULL, 
    deleted_at DATETIME, 
    PRIMARY KEY (user_id), 
    UNIQUE (password_reset_token), 
    UNIQUE (verification_token)
);

CREATE INDEX ix_users_account_locked ON users (account_locked);

CREATE INDEX ix_users_created_at ON users (created_at);

CREATE UNIQUE INDEX ix_users_email ON users (email);

CREATE INDEX ix_users_email_verified ON users (email_verified);

CREATE INDEX ix_users_is_deleted ON users (is_deleted);

CREATE INDEX ix_users_name ON users (name);

CREATE INDEX ix_users_role ON users (`role`);

CREATE TABLE tickets (
    ticket_id INTEGER NOT NULL AUTO_INCREMENT, 
    issue_description VARCHAR(2000) NOT NULL, 
    resolution_summary VARCHAR(2000), 
    customer_id INTEGER NOT NULL, 
    category_id INTEGER NOT NULL, 
    assigned_to INTEGER, 
    sla_id INTEGER NOT NULL, 
    status ENUM('new','assigned','in_progress','awaiting_customer','on_hold','resolved','closed','reopened') NOT NULL, 
    priority ENUM('low','medium','high','critical') NOT NULL, 
    severity ENUM('low','medium','high') NOT NULL, 
    first_response_at DATETIME, 
    first_response_sla_breached BOOL NOT NULL, 
    resolution_sla_breached BOOL NOT NULL, 
    sla_breach_time DATETIME, 
    created_at DATETIME NOT NULL, 
    updated_at DATETIME NOT NULL, 
    assigned_at DATETIME, 
    resolved_at DATETIME, 
    closed_at DATETIME, 
    reopened_at DATETIME, 
    response_time_hours FLOAT, 
    resolution_time_hours FLOAT, 
    reopen_count INTEGER NOT NULL, 
    is_deleted BOOL NOT NULL, 
    deleted_at DATETIME, 
    PRIMARY KEY (ticket_id), 
    FOREIGN KEY(assigned_to) REFERENCES users (user_id), 
    FOREIGN KEY(category_id) REFERENCES issue_categories (category_id), 
    FOREIGN KEY(customer_id) REFERENCES users (user_id), 
    FOREIGN KEY(sla_id) REFERENCES sla_rules (sla_id)
);

CREATE INDEX ix_tickets_assigned_to ON tickets (assigned_to);

CREATE INDEX ix_tickets_category_id ON tickets (category_id);

CREATE INDEX ix_tickets_created_at ON tickets (created_at);

CREATE INDEX ix_tickets_customer_id ON tickets (customer_id);

CREATE INDEX ix_tickets_first_response_sla_breached ON tickets (first_response_sla_breached);

CREATE INDEX ix_tickets_is_deleted ON tickets (is_deleted);

CREATE INDEX ix_tickets_priority ON tickets (priority);

CREATE INDEX ix_tickets_resolution_sla_breached ON tickets (resolution_sla_breached);

CREATE INDEX ix_tickets_status ON tickets (status);

CREATE TABLE user_sessions (
    session_id INTEGER NOT NULL AUTO_INCREMENT, 
    user_id INTEGER NOT NULL, 
    token_jti VARCHAR(64) NOT NULL, 
    refresh_token VARCHAR(512), 
    created_at DATETIME NOT NULL, 
    expires_at DATETIME NOT NULL, 
    last_activity DATETIME NOT NULL, 
    ip_address VARCHAR(45) NOT NULL, 
    user_agent VARCHAR(500), 
    device_type VARCHAR(50), 
    revoked BOOL NOT NULL, 
    revoked_at DATETIME, 
    revoke_reason VARCHAR(100), 
    PRIMARY KEY (session_id), 
    FOREIGN KEY(user_id) REFERENCES users (user_id), 
    UNIQUE (refresh_token)
);

CREATE INDEX ix_user_sessions_created_at ON user_sessions (created_at);

CREATE INDEX ix_user_sessions_expires_at ON user_sessions (expires_at);

CREATE INDEX ix_user_sessions_revoked ON user_sessions (revoked);

CREATE UNIQUE INDEX ix_user_sessions_token_jti ON user_sessions (token_jti);

CREATE INDEX ix_user_sessions_user_id ON user_sessions (user_id);

CREATE TABLE customer_feedback (
    feedback_id INTEGER NOT NULL AUTO_INCREMENT, 
    ticket_id INTEGER NOT NULL, 
    rating INTEGER NOT NULL, 
    comment VARCHAR(1000), 
    response_time_rating INTEGER, 
    resolution_quality_rating INTEGER, 
    agent_professionalism_rating INTEGER, 
    submitted_at DATETIME NOT NULL, 
    PRIMARY KEY (feedback_id), 
    FOREIGN KEY(ticket_id) REFERENCES tickets (ticket_id)
);

CREATE INDEX ix_customer_feedback_submitted_at ON customer_feedback (submitted_at);

CREATE UNIQUE INDEX ix_customer_feedback_ticket_id ON customer_feedback (ticket_id);

CREATE TABLE ticket_action_logs (
    log_id INTEGER NOT NULL AUTO_INCREMENT, 
    ticket_id INTEGER NOT NULL, 
    user_id INTEGER NOT NULL, 
    action_type VARCHAR(50) NOT NULL, 
    field_name VARCHAR(50), 
    old_value VARCHAR(500), 
    new_value VARCHAR(500), 
    action_note VARCHAR(1000), 
    ip_address VARCHAR(45), 
    user_agent VARCHAR(500), 
    request_id VARCHAR(64), 
    timestamp DATETIME NOT NULL, 
    PRIMARY KEY (log_id), 
    FOREIGN KEY(ticket_id) REFERENCES tickets (ticket_id), 
    FOREIGN KEY(user_id) REFERENCES users (user_id)
);

CREATE INDEX ix_ticket_action_logs_ticket_id ON ticket_action_logs (ticket_id);

CREATE INDEX ix_ticket_action_logs_timestamp ON ticket_action_logs (timestamp);

CREATE TABLE ticket_comments (
    comment_id INTEGER NOT NULL AUTO_INCREMENT, 
    ticket_id INTEGER NOT NULL, 
    user_id INTEGER NOT NULL, 
    parent_comment_id INTEGER, 
    content VARCHAR(10000) NOT NULL, 
    content_type VARCHAR(20) NOT NULL, 
    is_internal BOOL NOT NULL, 
    is_solution BOOL NOT NULL, 
    created_at DATETIME NOT NULL, 
    updated_at DATETIME, 
    edited BOOL NOT NULL, 
    is_deleted BOOL NOT NULL, 
    deleted_at DATETIME, 
    email_message_id VARCHAR(255), 
    PRIMARY KEY (comment_id), 
    FOREIGN KEY(parent_comment_id) REFERENCES ticket_comments (comment_id), 
    FOREIGN KEY(ticket_id) REFERENCES tickets (ticket_id), 
    FOREIGN KEY(user_id) REFERENCES users (user_id)
);

CREATE INDEX ix_ticket_comments_created_at ON ticket_comments (created_at);

CREATE INDEX ix_ticket_comments_is_deleted ON ticket_comments (is_deleted);

CREATE INDEX ix_ticket_comments_is_internal ON ticket_comments (is_internal);

CREATE INDEX ix_ticket_comments_ticket_id ON ticket_comments (ticket_id);

CREATE TABLE ticket_tags (
    ticket_id INTEGER NOT NULL, 
    tag_id INTEGER NOT NULL, 
    tagged_at DATETIME NOT NULL, 
    tagged_by INTEGER NOT NULL, 
    PRIMARY KEY (ticket_id, tag_id), 
    FOREIGN KEY(tag_id) REFERENCES tags (tag_id), 
    FOREIGN KEY(tagged_by) REFERENCES users (user_id), 
    FOREIGN KEY(ticket_id) REFERENCES tickets (ticket_id)
);

CREATE TABLE ticket_attachments (
    attachment_id INTEGER NOT NULL AUTO_INCREMENT, 
    ticket_id INTEGER NOT NULL, 
    comment_id INTEGER, 
    uploaded_by INTEGER NOT NULL, 
    original_filename VARCHAR(255) NOT NULL, 
    stored_filename VARCHAR(255) NOT NULL, 
    file_size INTEGER NOT NULL, 
    mime_type VARCHAR(100) NOT NULL, 
    file_hash VARCHAR(64) NOT NULL, 
    storage_provider VARCHAR(20) NOT NULL, 
    storage_path VARCHAR(500) NOT NULL, 
    storage_url VARCHAR(500), 
    url_expires_at DATETIME, 
    virus_scanned BOOL NOT NULL, 
    scan_result VARCHAR(50), 
    scan_date DATETIME, 
    is_safe BOOL NOT NULL, 
    uploaded_at DATETIME NOT NULL, 
    is_deleted BOOL NOT NULL, 
    deleted_at DATETIME, 
    PRIMARY KEY (attachment_id), 
    FOREIGN KEY(comment_id) REFERENCES ticket_comments (comment_id), 
    FOREIGN KEY(ticket_id) REFERENCES tickets (ticket_id), 
    FOREIGN KEY(uploaded_by) REFERENCES users (user_id), 
    UNIQUE (stored_filename)
);

CREATE INDEX ix_ticket_attachments_file_hash ON ticket_attachments (file_hash);

CREATE INDEX ix_ticket_attachments_is_deleted ON ticket_attachments (is_deleted);

CREATE INDEX ix_ticket_attachments_is_safe ON ticket_attachments (is_safe);

CREATE INDEX ix_ticket_attachments_ticket_id ON ticket_attachments (ticket_id);

CREATE INDEX ix_ticket_attachments_uploaded_at ON ticket_attachments (uploaded_at);

DROP INDEX ticket_id ON feedback;

DROP TABLE feedback;

DROP INDEX ix_ticket_assigned_to_id ON ticket;

DROP INDEX ix_ticket_created_at ON ticket;

DROP INDEX ix_ticket_priority ON ticket;

DROP INDEX ix_ticket_severity ON ticket;

DROP INDEX ix_ticket_status ON ticket;

DROP TABLE ticket;

DROP INDEX ix_issuecategory_category_name ON issuecategory;

DROP TABLE issuecategory;

DROP INDEX ix_user_email ON user;

DROP INDEX ix_user_name ON user;

DROP TABLE user;

DROP TABLE ticketactionlog;

DROP TABLE slarule;

DROP TABLE aiclassification;

INSERT INTO alembic_version (version_num) VALUES ('d09977bbb695');

