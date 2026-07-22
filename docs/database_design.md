# STWAS — Database Design Document

## Overview
The STWAS database is hosted on **Supabase (PostgreSQL)**. The schema follows a normalized
3NF design with UUID primary keys, ENUM types, and cascading deletes.

---

## Entity Relationship Diagram

```
users (1) ─────────────────────── (*) project_members
  │                                        │
  │ (owner_id)                    (user_id, project_id)
  ↓                                        │
projects (1) ──────────────────── (*) project_members
  │
  │ (project_id)
  ↓
tasks (*)
  │
  │ (task_id)
  ↓
task_history (*)

users (1) ──── (*) tasks [assigned_to]
users (1) ──── (*) notifications
```

---

## Tables

### users
| Column | Type | Constraints | Default |
|---|---|---|---|
| user_id | UUID | PK | gen_random_uuid() |
| name | VARCHAR(100) | NOT NULL | |
| email | VARCHAR(255) | NOT NULL, UNIQUE | |
| password_hash | VARCHAR(255) | NOT NULL | |
| role | ENUM(admin, manager, employee) | NOT NULL | employee |
| is_active | BOOLEAN | NOT NULL | true |
| created_at | TIMESTAMPTZ | | NOW() |

**Indexes:** `ix_users_email`

---

### projects
| Column | Type | Constraints | Default |
|---|---|---|---|
| project_id | UUID | PK | gen_random_uuid() |
| project_name | VARCHAR(200) | NOT NULL | |
| description | TEXT | nullable | |
| owner_id | UUID | FK → users.user_id CASCADE | |
| status | ENUM(active, completed, archived) | NOT NULL | active |
| created_at | TIMESTAMPTZ | | NOW() |

---

### project_members
| Column | Type | Constraints | Default |
|---|---|---|---|
| member_id | UUID | PK | gen_random_uuid() |
| project_id | UUID | FK → projects.project_id CASCADE | |
| user_id | UUID | FK → users.user_id CASCADE | |
| role | ENUM(manager, member) | NOT NULL | member |

**Unique constraint:** (project_id, user_id)

---

### tasks
| Column | Type | Constraints | Default |
|---|---|---|---|
| task_id | UUID | PK | gen_random_uuid() |
| project_id | UUID | FK → projects.project_id CASCADE | |
| assigned_to | UUID | FK → users.user_id SET NULL | nullable |
| title | VARCHAR(300) | NOT NULL | |
| description | TEXT | nullable | |
| priority | ENUM(critical, high, medium, low) | NOT NULL | medium |
| status | ENUM(pending, in_progress, review, completed, cancelled) | NOT NULL | pending |
| due_date | DATE | nullable | |
| created_at | TIMESTAMPTZ | | NOW() |

**Indexes:** `ix_tasks_project_id`

---

### task_history
| Column | Type | Constraints | Default |
|---|---|---|---|
| history_id | UUID | PK | gen_random_uuid() |
| task_id | UUID | FK → tasks.task_id CASCADE | |
| changed_by | UUID | FK → users.user_id SET NULL | nullable |
| old_status | ENUM (task_status) | nullable | |
| new_status | ENUM (task_status) | NOT NULL | |
| updated_at | TIMESTAMPTZ | | NOW() |

**Indexes:** `ix_task_history_task_id`

---

### notifications
| Column | Type | Constraints | Default |
|---|---|---|---|
| notification_id | UUID | PK | gen_random_uuid() |
| user_id | UUID | FK → users.user_id CASCADE | |
| message | TEXT | NOT NULL | |
| notification_type | ENUM(assignment, reminder, status_update, general) | NOT NULL | general |
| status | ENUM(pending, sent, failed) | NOT NULL | pending |
| created_at | TIMESTAMPTZ | | NOW() |

**Indexes:** `ix_notifications_user_id`

---

## ENUM Types Summary

| Enum Name | Values |
|---|---|
| user_role_enum | admin, manager, employee |
| project_status_enum | active, completed, archived |
| project_member_role_enum | manager, member |
| task_priority_enum | critical, high, medium, low |
| task_status_enum | pending, in_progress, review, completed, cancelled |
| notification_type_enum | assignment, reminder, status_update, general |
| notification_status_enum | pending, sent, failed |

---

## Data Structures Mapping to Database

| Data Structure | Database Counterpart | Purpose |
|---|---|---|
| Queue (in-memory) | notifications.status='pending' | Buffer before Celery delivery |
| Stack (in-memory) | task_history table | Persisted history; stack = LIFO view |
| HashMap (in-memory) | Session tokens (stateless JWT) | Quick session lookups |
| Priority Queue (heap) | tasks.priority + due_date | Urgency-based task scheduling |
| Graph (in-memory) | tasks.project_id (dependency edges) | DAG of task prerequisites |
