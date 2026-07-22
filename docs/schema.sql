-- ============================================================
--  STWAS — Smart Task & Workflow Automation System
--  Supabase / PostgreSQL Schema
--
--  Run this file in Supabase → SQL Editor (New query)
--  Order: ENUMS → TABLES → INDEXES → TRIGGERS → RLS
-- ============================================================

-- ────────────────────────────────────────────────────────────
--  EXTENSION  (needed for gen_random_uuid)
-- ────────────────────────────────────────────────────────────
CREATE EXTENSION IF NOT EXISTS "pgcrypto";


-- ════════════════════════════════════════════════════════════
--  ENUM TYPES
-- ════════════════════════════════════════════════════════════

-- User roles
DO $$ BEGIN
    CREATE TYPE user_role_enum AS ENUM ('admin', 'manager', 'employee');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

-- Project status
DO $$ BEGIN
    CREATE TYPE project_status_enum AS ENUM ('active', 'completed', 'archived');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

-- Project member role
DO $$ BEGIN
    CREATE TYPE project_member_role_enum AS ENUM ('manager', 'member');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

-- Task priority
DO $$ BEGIN
    CREATE TYPE task_priority_enum AS ENUM ('critical', 'high', 'medium', 'low');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

-- Task / workflow status
DO $$ BEGIN
    CREATE TYPE task_status_enum AS ENUM (
        'pending', 'in_progress', 'review', 'completed', 'cancelled'
    );
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

-- Notification type
DO $$ BEGIN
    CREATE TYPE notification_type_enum AS ENUM (
        'assignment', 'reminder', 'status_update', 'general'
    );
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

-- Notification delivery status
DO $$ BEGIN
    CREATE TYPE notification_status_enum AS ENUM ('pending', 'sent', 'failed');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;


-- ════════════════════════════════════════════════════════════
--  TABLES
-- ════════════════════════════════════════════════════════════

-- ────────────────────────────────────────────────────────────
--  users
-- ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
    user_id       UUID                PRIMARY KEY DEFAULT gen_random_uuid(),
    name          VARCHAR(100)        NOT NULL,
    email         VARCHAR(255)        NOT NULL UNIQUE,
    password_hash VARCHAR(255)        NOT NULL,
    role          user_role_enum      NOT NULL DEFAULT 'employee',
    is_active     BOOLEAN             NOT NULL DEFAULT TRUE,
    created_at    TIMESTAMPTZ         NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE  users                IS 'Application users with role-based access control.';
COMMENT ON COLUMN users.password_hash  IS 'bcrypt hash — never store plain text.';
COMMENT ON COLUMN users.role           IS 'admin | manager | employee';


-- ────────────────────────────────────────────────────────────
--  projects
-- ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS projects (
    project_id   UUID                 PRIMARY KEY DEFAULT gen_random_uuid(),
    project_name VARCHAR(200)         NOT NULL,
    description  TEXT,
    owner_id     UUID                 NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    status       project_status_enum  NOT NULL DEFAULT 'active',
    created_at   TIMESTAMPTZ          NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE  projects            IS 'Top-level work containers owned by a user.';
COMMENT ON COLUMN projects.status     IS 'active | completed | archived';


-- ────────────────────────────────────────────────────────────
--  project_members  (many-to-many: projects ↔ users)
-- ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS project_members (
    member_id   UUID                       PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id  UUID                       NOT NULL REFERENCES projects(project_id) ON DELETE CASCADE,
    user_id     UUID                       NOT NULL REFERENCES users(user_id)    ON DELETE CASCADE,
    role        project_member_role_enum   NOT NULL DEFAULT 'member',
    UNIQUE (project_id, user_id)
);

COMMENT ON TABLE  project_members       IS 'Users assigned to projects with a project-level role.';
COMMENT ON COLUMN project_members.role  IS 'manager | member (within this project)';


-- ────────────────────────────────────────────────────────────
--  tasks
-- ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS tasks (
    task_id     UUID                 PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id  UUID                 NOT NULL REFERENCES projects(project_id) ON DELETE CASCADE,
    assigned_to UUID                 REFERENCES users(user_id) ON DELETE SET NULL,
    title       VARCHAR(300)         NOT NULL,
    description TEXT,
    priority    task_priority_enum   NOT NULL DEFAULT 'medium',
    status      task_status_enum     NOT NULL DEFAULT 'pending',
    due_date    DATE,
    created_at  TIMESTAMPTZ          NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE  tasks              IS 'Work items belonging to a project.';
COMMENT ON COLUMN tasks.priority     IS 'critical > high > medium > low  (Priority Queue ordering)';
COMMENT ON COLUMN tasks.status       IS 'Workflow state machine: pending → in_progress → review → completed';
COMMENT ON COLUMN tasks.assigned_to  IS 'NULL means unassigned.';


-- ────────────────────────────────────────────────────────────
--  task_history  (Stack — LIFO view of status changes)
-- ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS task_history (
    history_id  UUID               PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id     UUID               NOT NULL REFERENCES tasks(task_id) ON DELETE CASCADE,
    changed_by  UUID               REFERENCES users(user_id) ON DELETE SET NULL,
    old_status  task_status_enum,               -- NULL on first creation
    new_status  task_status_enum   NOT NULL,
    updated_at  TIMESTAMPTZ        NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE  task_history           IS 'Immutable log of every workflow transition (Stack data structure).';
COMMENT ON COLUMN task_history.old_status IS 'NULL when the task is first created.';


-- ────────────────────────────────────────────────────────────
--  notifications  (Queue — FIFO delivery via Celery)
-- ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS notifications (
    notification_id   UUID                       PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id           UUID                       NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    message           TEXT                       NOT NULL,
    notification_type notification_type_enum     NOT NULL DEFAULT 'general',
    status            notification_status_enum   NOT NULL DEFAULT 'pending',
    created_at        TIMESTAMPTZ                NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE  notifications        IS 'Notification queue (FIFO). Celery workers process pending rows.';
COMMENT ON COLUMN notifications.status IS 'pending → sent | failed';


-- ════════════════════════════════════════════════════════════
--  INDEXES  (for common query patterns)
-- ════════════════════════════════════════════════════════════

-- users
CREATE INDEX IF NOT EXISTS ix_users_email
    ON users (email);

CREATE INDEX IF NOT EXISTS ix_users_role
    ON users (role);

-- projects
CREATE INDEX IF NOT EXISTS ix_projects_owner_id
    ON projects (owner_id);

CREATE INDEX IF NOT EXISTS ix_projects_status
    ON projects (status);

-- project_members
CREATE INDEX IF NOT EXISTS ix_project_members_project_id
    ON project_members (project_id);

CREATE INDEX IF NOT EXISTS ix_project_members_user_id
    ON project_members (user_id);

-- tasks
CREATE INDEX IF NOT EXISTS ix_tasks_project_id
    ON tasks (project_id);

CREATE INDEX IF NOT EXISTS ix_tasks_assigned_to
    ON tasks (assigned_to);

CREATE INDEX IF NOT EXISTS ix_tasks_status
    ON tasks (status);

CREATE INDEX IF NOT EXISTS ix_tasks_priority
    ON tasks (priority);

CREATE INDEX IF NOT EXISTS ix_tasks_due_date
    ON tasks (due_date);

-- task_history
CREATE INDEX IF NOT EXISTS ix_task_history_task_id
    ON task_history (task_id);

CREATE INDEX IF NOT EXISTS ix_task_history_updated_at
    ON task_history (updated_at DESC);

-- notifications
CREATE INDEX IF NOT EXISTS ix_notifications_user_id
    ON notifications (user_id);

CREATE INDEX IF NOT EXISTS ix_notifications_status
    ON notifications (status);

CREATE INDEX IF NOT EXISTS ix_notifications_created_at
    ON notifications (created_at ASC);   -- FIFO ordering


-- ════════════════════════════════════════════════════════════
--  TRIGGERS
-- ════════════════════════════════════════════════════════════

-- Auto-insert the initial task_history row when a task is created
CREATE OR REPLACE FUNCTION fn_task_insert_history()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO task_history (task_id, changed_by, old_status, new_status)
    VALUES (NEW.task_id, NULL, NULL, NEW.status);
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_task_insert_history ON tasks;
CREATE TRIGGER trg_task_insert_history
    AFTER INSERT ON tasks
    FOR EACH ROW EXECUTE FUNCTION fn_task_insert_history();

-- Auto-insert a task_history row whenever task.status changes
CREATE OR REPLACE FUNCTION fn_task_status_change()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.status <> OLD.status THEN
        INSERT INTO task_history (task_id, changed_by, old_status, new_status)
        VALUES (NEW.task_id, NULL, OLD.status, NEW.status);
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_task_status_change ON tasks;
CREATE TRIGGER trg_task_status_change
    AFTER UPDATE OF status ON tasks
    FOR EACH ROW EXECUTE FUNCTION fn_task_status_change();


-- ════════════════════════════════════════════════════════════
--  ROW LEVEL SECURITY (RLS)
--  Enable for production use. The STWAS API uses a service-role
--  key that bypasses RLS, so policies here are for direct client
--  access (e.g., Supabase JS SDK / dashboard queries).
-- ════════════════════════════════════════════════════════════

ALTER TABLE users              ENABLE ROW LEVEL SECURITY;
ALTER TABLE projects           ENABLE ROW LEVEL SECURITY;
ALTER TABLE project_members    ENABLE ROW LEVEL SECURITY;
ALTER TABLE tasks              ENABLE ROW LEVEL SECURITY;
ALTER TABLE task_history       ENABLE ROW LEVEL SECURITY;
ALTER TABLE notifications      ENABLE ROW LEVEL SECURITY;

-- Service role (used by the API) bypasses RLS automatically.
-- These policies cover direct Supabase client access:

-- users: everyone can read active users (for autocomplete etc.)
CREATE POLICY "Public read active users"
    ON users FOR SELECT
    USING (is_active = TRUE);

-- projects: members can see their own projects
CREATE POLICY "Members see their projects"
    ON projects FOR SELECT
    USING (
        owner_id = auth.uid()
        OR project_id IN (
            SELECT project_id FROM project_members WHERE user_id = auth.uid()
        )
    );

-- tasks: project members see tasks
CREATE POLICY "Members see project tasks"
    ON tasks FOR SELECT
    USING (
        project_id IN (
            SELECT project_id FROM project_members WHERE user_id = auth.uid()
        )
        OR project_id IN (
            SELECT project_id FROM projects WHERE owner_id = auth.uid()
        )
    );

-- notifications: users only see their own
CREATE POLICY "Own notifications only"
    ON notifications FOR SELECT
    USING (user_id = auth.uid());


-- ════════════════════════════════════════════════════════════
--  VERIFICATION QUERIES  (run manually to confirm)
-- ════════════════════════════════════════════════════════════

-- Uncomment to verify after running:

-- SELECT table_name FROM information_schema.tables
-- WHERE table_schema = 'public'
-- ORDER BY table_name;

-- SELECT typname FROM pg_type
-- WHERE typtype = 'e'
-- ORDER BY typname;

-- SELECT indexname, tablename FROM pg_indexes
-- WHERE schemaname = 'public'
-- ORDER BY tablename, indexname;
