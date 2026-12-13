-- IT Management Suite Database Initialization
-- This script runs on first database creation

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Create custom types
CREATE TYPE computer_status AS ENUM ('online', 'offline', 'unknown', 'maintenance');
CREATE TYPE operating_system AS ENUM ('windows_10', 'windows_11', 'windows_server_2016', 'windows_server_2019', 'windows_server_2022', 'linux', 'macos', 'other');
CREATE TYPE user_role AS ENUM ('super_admin', 'admin', 'technician', 'viewer');
CREATE TYPE alert_severity AS ENUM ('info', 'warning', 'critical');
CREATE TYPE alert_status AS ENUM ('active', 'acknowledged', 'resolved', 'suppressed');
CREATE TYPE metric_type AS ENUM ('cpu_usage', 'ram_usage', 'disk_usage', 'network_in', 'network_out', 'disk_read', 'disk_write', 'process_count', 'temperature', 'fan_speed', 'uptime');
CREATE TYPE deployment_status AS ENUM ('pending', 'approved', 'rejected', 'in_progress', 'success', 'failed', 'rolled_back', 'cancelled');
CREATE TYPE task_status AS ENUM ('pending', 'downloading', 'installing', 'verifying', 'success', 'failed', 'rolling_back', 'skipped');
CREATE TYPE package_type AS ENUM ('msi', 'exe', 'powershell', 'script', 'zip');
CREATE TYPE ticket_status AS ENUM ('open', 'in_progress', 'pending_user', 'pending_vendor', 'resolved', 'closed', 'reopened');
CREATE TYPE ticket_priority AS ENUM ('low', 'medium', 'high', 'critical', 'urgent');
CREATE TYPE ticket_source AS ENUM ('email', 'portal', 'phone', 'chat', 'monitoring', 'manual', 'api');
CREATE TYPE asset_type AS ENUM ('computer', 'laptop', 'server', 'monitor', 'printer', 'network_device', 'mobile', 'tablet', 'peripheral', 'software', 'license', 'other');
CREATE TYPE asset_status AS ENUM ('active', 'in_storage', 'deployed', 'maintenance', 'retired', 'disposed', 'lost', 'stolen');
CREATE TYPE lifecycle_stage AS ENUM ('planning', 'procurement', 'receiving', 'deployment', 'operation', 'maintenance', 'retirement', 'disposal');
CREATE TYPE device_type AS ENUM ('switch', 'router', 'firewall', 'access_point', 'printer', 'server', 'ups', 'nas', 'camera', 'phone', 'other');
CREATE TYPE device_status AS ENUM ('up', 'down', 'degraded', 'unknown', 'maintenance');
CREATE TYPE snmp_version AS ENUM ('1', '2c', '3');
CREATE TYPE update_classification AS ENUM ('critical', 'security', 'definition', 'driver', 'feature_pack', 'rollup', 'service_pack', 'tool', 'update', 'upgrade');
CREATE TYPE update_status AS ENUM ('not_installed', 'installed', 'failed', 'pending_reboot', 'downloading', 'downloaded', 'installing');
CREATE TYPE approval_status AS ENUM ('unapproved', 'approved', 'declined', 'manual');
CREATE TYPE deployment_phase AS ENUM ('planning', 'downloading', 'staging', 'installing', 'rebooting', 'verifying', 'completed', 'failed', 'rolled_back');
CREATE TYPE vulnerability_severity AS ENUM ('critical', 'high', 'medium', 'low', 'info');
CREATE TYPE compliance_status AS ENUM ('compliant', 'non_compliant', 'unknown', 'not_applicable');
CREATE TYPE antivirus_product AS ENUM ('defender', 'sophos', 'symantec', 'mcafee', 'trend_micro', 'kaspersky', 'bitdefender', 'other', 'none');
CREATE TYPE antivirus_status AS ENUM ('healthy', 'outdated', 'disabled', 'expired', 'error', 'unknown');
CREATE TYPE scan_status AS ENUM ('pending', 'running', 'completed', 'failed', 'cancelled');
CREATE TYPE audit_action AS ENUM ('create', 'read', 'update', 'delete', 'login', 'logout', 'login_failed', 'password_change', 'permission_change', 'export', 'import', 'deploy', 'scan', 'approve', 'reject', 'acknowledge', 'resolve', 'remote_session', 'command_execute', 'file_transfer');

-- Create indexes for better performance
-- These will be created by SQLAlchemy models, but we can add some here

-- Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Grant permissions
GRANT ALL PRIVILEGES ON DATABASE it_management TO postgres;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO postgres;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO postgres;