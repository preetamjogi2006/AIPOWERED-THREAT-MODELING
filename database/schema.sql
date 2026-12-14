-- ============================================================
-- SecuraEmbed – AI-Powered CCTV Security Monitoring
-- Database Schema for MySQL (securaembed_cctv)
-- ============================================================

CREATE DATABASE IF NOT EXISTS securaembed_cctv
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE securaembed_cctv;

-- ============================================================
-- USERS
-- ============================================================
CREATE TABLE IF NOT EXISTS users (
  id              INT AUTO_INCREMENT PRIMARY KEY,
  username        VARCHAR(100) NOT NULL UNIQUE,
  email           VARCHAR(255) NOT NULL UNIQUE,
  password_hash   VARCHAR(255) NOT NULL,
  role            ENUM('central_authority_admin','cctv_owner') NOT NULL DEFAULT 'cctv_owner',
  full_name       VARCHAR(255),
  phone           VARCHAR(30),
  is_active       TINYINT(1) NOT NULL DEFAULT 1,
  created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_users_role (role)
) ENGINE=InnoDB;

-- ============================================================
-- CCTV DEVICES
-- ============================================================
CREATE TABLE IF NOT EXISTS cctv_devices (
  id              INT AUTO_INCREMENT PRIMARY KEY,
  owner_id        INT NOT NULL,
  camera_name     VARCHAR(255) NOT NULL,
  manufacturer    VARCHAR(255),
  model           VARCHAR(255),
  ip_address      VARCHAR(45) NOT NULL,
  port            INT DEFAULT 80,
  installation_location VARCHAR(500),
  camera_type     ENUM('dome','bullet','ptz','fisheye','box','other') DEFAULT 'dome',
  connection_type ENUM('wired','wireless','poe','other') DEFAULT 'wired',
  onvif_username  VARCHAR(255),
  onvif_password_enc VARCHAR(512),
  rtsp_url        VARCHAR(1000),
  monitoring_status ENUM('active','inactive','maintenance') DEFAULT 'active',
  connection_status ENUM('online','offline','unknown') DEFAULT 'unknown',
  last_seen       DATETIME,
  supports_onvif  TINYINT(1) DEFAULT 0,
  supports_rtsp   TINYINT(1) DEFAULT 0,
  supports_https  TINYINT(1) DEFAULT 0,
  firmware_version VARCHAR(100),
  serial_number   VARCHAR(255),
  notes           TEXT,
  created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (owner_id) REFERENCES users(id) ON DELETE CASCADE,
  INDEX idx_devices_owner (owner_id),
  INDEX idx_devices_ip (ip_address),
  INDEX idx_devices_status (connection_status)
) ENGINE=InnoDB;

-- ============================================================
-- CAMERA CAPABILITIES
-- ============================================================
CREATE TABLE IF NOT EXISTS camera_capabilities (
  id          INT AUTO_INCREMENT PRIMARY KEY,
  device_id   INT NOT NULL UNIQUE,
  ptz         TINYINT(1) DEFAULT 0,
  two_way_audio TINYINT(1) DEFAULT 0,
  motion_detection TINYINT(1) DEFAULT 0,
  night_vision TINYINT(1) DEFAULT 0,
  onvif_events TINYINT(1) DEFAULT 0,
  raw_capabilities JSON,
  updated_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (device_id) REFERENCES cctv_devices(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ============================================================
-- MONITORING GATEWAYS
-- ============================================================
CREATE TABLE IF NOT EXISTS monitoring_gateways (
  id              INT AUTO_INCREMENT PRIMARY KEY,
  gateway_name    VARCHAR(255) NOT NULL,
  api_key_hash    VARCHAR(512) NOT NULL,
  owner_id        INT NOT NULL,
  description     TEXT,
  connection_type ENUM('mirror_port','network_tap','firewall_telemetry','other') DEFAULT 'mirror_port',
  ip_address      VARCHAR(45),
  status          ENUM('active','inactive','error') DEFAULT 'inactive',
  last_heartbeat  DATETIME,
  last_event_time DATETIME,
  version         VARCHAR(50),
  created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (owner_id) REFERENCES users(id) ON DELETE CASCADE,
  INDEX idx_gateways_owner (owner_id),
  INDEX idx_gateways_status (status)
) ENGINE=InnoDB;

-- ============================================================
-- SECURITY EVENTS (raw collected events)
-- ============================================================
CREATE TABLE IF NOT EXISTS security_events (
  id              BIGINT AUTO_INCREMENT PRIMARY KEY,
  device_id       INT,
  gateway_id      INT,
  source_ip       VARCHAR(45),
  destination_ip  VARCHAR(45),
  event_type      ENUM(
    'failed_login','rtsp_attempt','auth_failure',
    'unknown_ip_access','stream_session','port_scan',
    'connection_attempt','onvif_event','gateway_event','other'
  ) NOT NULL,
  protocol        VARCHAR(50),
  port            INT,
  raw_data        JSON,
  event_time      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  is_simulated    TINYINT(1) DEFAULT 0,
  processed       TINYINT(1) DEFAULT 0,
  created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (device_id) REFERENCES cctv_devices(id) ON DELETE SET NULL,
  FOREIGN KEY (gateway_id) REFERENCES monitoring_gateways(id) ON DELETE SET NULL,
  INDEX idx_events_device (device_id),
  INDEX idx_events_source_ip (source_ip),
  INDEX idx_events_type (event_type),
  INDEX idx_events_time (event_time),
  INDEX idx_events_processed (processed)
) ENGINE=InnoDB;

-- ============================================================
-- DETECTION RULES
-- ============================================================
CREATE TABLE IF NOT EXISTS detection_rules (
  id              INT AUTO_INCREMENT PRIMARY KEY,
  rule_name       VARCHAR(255) NOT NULL,
  description     TEXT,
  event_type      VARCHAR(100),
  threshold       INT DEFAULT 5,
  time_window_seconds INT DEFAULT 120,
  severity        ENUM('low','medium','high','critical') DEFAULT 'medium',
  is_active       TINYINT(1) DEFAULT 1,
  created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ============================================================
-- SECURITY INCIDENTS
-- ============================================================
CREATE TABLE IF NOT EXISTS security_incidents (
  id              INT AUTO_INCREMENT PRIMARY KEY,
  incident_ref    VARCHAR(50) NOT NULL UNIQUE,
  device_id       INT,
  source_ip       VARCHAR(45),
  event_category  VARCHAR(100) NOT NULL,
  detection_method ENUM('direct_camera','network_gateway','correlation','manual') NOT NULL,
  severity        ENUM('low','medium','high','critical') NOT NULL,
  confidence      TINYINT UNSIGNED NOT NULL DEFAULT 50 COMMENT 'Percentage 0-100',
  status          ENUM('open','investigating','resolved','false_positive') DEFAULT 'open',
  description     TEXT,
  recommended_action TEXT,
  rule_id         INT,
  is_simulated    TINYINT(1) DEFAULT 0,
  detected_at     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  resolved_at     DATETIME,
  created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (device_id) REFERENCES cctv_devices(id) ON DELETE SET NULL,
  FOREIGN KEY (rule_id) REFERENCES detection_rules(id) ON DELETE SET NULL,
  INDEX idx_incidents_device (device_id),
  INDEX idx_incidents_severity (severity),
  INDEX idx_incidents_status (status),
  INDEX idx_incidents_time (detected_at)
) ENGINE=InnoDB;

-- ============================================================
-- INCIDENT EVIDENCE
-- ============================================================
CREATE TABLE IF NOT EXISTS incident_evidence (
  id              INT AUTO_INCREMENT PRIMARY KEY,
  incident_id     INT NOT NULL,
  event_id        BIGINT,
  evidence_type   VARCHAR(100),
  description     TEXT,
  raw_data        JSON,
  created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (incident_id) REFERENCES security_incidents(id) ON DELETE CASCADE,
  FOREIGN KEY (event_id) REFERENCES security_events(id) ON DELETE SET NULL,
  INDEX idx_evidence_incident (incident_id)
) ENGINE=InnoDB;

-- ============================================================
-- NOTIFICATIONS
-- ============================================================
CREATE TABLE IF NOT EXISTS notifications (
  id              INT AUTO_INCREMENT PRIMARY KEY,
  incident_id     INT NOT NULL,
  recipient_id    INT NOT NULL,
  notification_type ENUM('websocket','email','sms') NOT NULL,
  status          ENUM('pending','sent','delivered','failed','acknowledged') DEFAULT 'pending',
  message         TEXT,
  sent_at         DATETIME,
  acknowledged_at DATETIME,
  created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (incident_id) REFERENCES security_incidents(id) ON DELETE CASCADE,
  FOREIGN KEY (recipient_id) REFERENCES users(id) ON DELETE CASCADE,
  INDEX idx_notif_incident (incident_id),
  INDEX idx_notif_recipient (recipient_id),
  INDEX idx_notif_status (status)
) ENGINE=InnoDB;

-- ============================================================
-- NOTIFICATION DELIVERY LOGS
-- ============================================================
CREATE TABLE IF NOT EXISTS notification_delivery_logs (
  id              INT AUTO_INCREMENT PRIMARY KEY,
  notification_id INT NOT NULL,
  attempt_number  INT DEFAULT 1,
  status          ENUM('success','failed') NOT NULL,
  error_message   TEXT,
  attempted_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (notification_id) REFERENCES notifications(id) ON DELETE CASCADE,
  INDEX idx_delivery_notification (notification_id)
) ENGINE=InnoDB;

-- ============================================================
-- AI ANALYSIS RESULTS
-- ============================================================
CREATE TABLE IF NOT EXISTS ai_analysis_results (
  id              INT AUTO_INCREMENT PRIMARY KEY,
  incident_id     INT NOT NULL UNIQUE,
  what_happened   TEXT,
  why_suspicious  TEXT,
  security_impact TEXT,
  severity_assessment TEXT,
  investigation_guidance TEXT,
  recommended_actions TEXT,
  risk_summary    TEXT,
  mitigation_suggestions TEXT,
  raw_response    TEXT,
  model_used      VARCHAR(100),
  tokens_used     INT,
  analyzed_at     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (incident_id) REFERENCES security_incidents(id) ON DELETE CASCADE,
  INDEX idx_ai_incident (incident_id)
) ENGINE=InnoDB;

-- ============================================================
-- SECURITY REPORTS
-- ============================================================
CREATE TABLE IF NOT EXISTS security_reports (
  id              INT AUTO_INCREMENT PRIMARY KEY,
  report_ref      VARCHAR(50) NOT NULL UNIQUE,
  incident_id     INT NOT NULL,
  generated_by    INT NOT NULL,
  file_path       VARCHAR(1000),
  file_size_bytes INT,
  investigation_status VARCHAR(100) DEFAULT 'Under Review',
  generated_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (incident_id) REFERENCES security_incidents(id) ON DELETE RESTRICT,
  FOREIGN KEY (generated_by) REFERENCES users(id) ON DELETE RESTRICT,
  INDEX idx_reports_incident (incident_id),
  INDEX idx_reports_user (generated_by)
) ENGINE=InnoDB;

-- ============================================================
-- AUDIT LOGS
-- ============================================================
CREATE TABLE IF NOT EXISTS audit_logs (
  id              BIGINT AUTO_INCREMENT PRIMARY KEY,
  user_id         INT,
  action          VARCHAR(255) NOT NULL,
  resource_type   VARCHAR(100),
  resource_id     INT,
  details         JSON,
  ip_address      VARCHAR(45),
  created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
  INDEX idx_audit_user (user_id),
  INDEX idx_audit_action (action),
  INDEX idx_audit_time (created_at)
) ENGINE=InnoDB;

-- ============================================================
-- DEFAULT DETECTION RULES
-- ============================================================
INSERT INTO detection_rules (rule_name, description, event_type, threshold, time_window_seconds, severity) VALUES
('Brute Force Login', 'Repeated failed login attempts from the same IP', 'failed_login', 5, 120, 'high'),
('Unknown IP Access', 'Unknown IP repeatedly accessing CCTV services', 'unknown_ip_access', 3, 300, 'high'),
('RTSP Flood', 'Repeated RTSP connection attempts from same IP', 'rtsp_attempt', 10, 60, 'medium'),
('Auth Failure Storm', 'Multiple authentication failures in short window', 'auth_failure', 5, 60, 'critical'),
('Port Scan Detection', 'Systematic port scanning against camera IPs', 'port_scan', 20, 30, 'high');

-- ============================================================
-- DEFAULT ADMIN USER (password: Admin@SecuraEmbed1)
-- bcrypt hash generated separately — update after first run
-- ============================================================
INSERT INTO users (username, email, password_hash, role, full_name) VALUES
('admin', 'admin@securaembed.local', '$2b$12$PLACEHOLDER_HASH_REPLACE_ON_INIT', 'central_authority_admin', 'Central Authority Admin');
