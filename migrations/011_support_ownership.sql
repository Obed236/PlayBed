ALTER TABLE admin_reports ADD COLUMN owner_key TEXT;
CREATE INDEX IF NOT EXISTS admin_reports_owner ON admin_reports(owner_key, created_at);
