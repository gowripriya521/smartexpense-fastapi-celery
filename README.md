# SmartExpense — Asynchronous Team Expense & Approval Backend API

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PostgreSQL 16](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Celery](https://img.shields.io/badge/Celery-Distributed%20Task%20Queue-37814A?logo=celery&logoColor=white)](https://docs.celeryq.dev/)
[![Redis](https://img.shields.io/badge/Redis-7-DC382D?logo=redis&logoColor=white)](https://redis.io/)
[![Docker Compose](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](https://docs.docker.com/compose/)

**SmartExpense** is a production-style, asynchronous **expense management and approval workflow REST API** built with **Python**, **FastAPI**, **PostgreSQL**, **SQLAlchemy 2.0**, **Celery**, **Redis**, and **Docker Compose**.

Designed around modern SaaS backend architecture patterns, SmartExpense decouples fast HTTP request-response cycles from slow I/O operations—such as passwordless **Email OTP authentication**, manager approval alerts, and scheduled daily digests—using distributed background workers and message brokers.

---

## Table of Contents

- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [End-to-End Request & Email Sequence Flow](#end-to-end-request--email-sequence-flow)
- [Tech Stack](#tech-stack)
- [Core Business Logic & Policy Rules](#core-business-logic--policy-rules)
- [Database Schema](#database-schema)
- [REST API Specification](#rest-api-specification)
- [Celery Background Tasks & Cron Jobs](#celery-background-tasks--cron-jobs)
- [Project Structure](#project-structure)
- [Quick Start with Docker Compose](#quick-start-with-docker-compose)
- [Engineering Best Practices Implemented](#engineering-best-practices-implemented)

---

## Key Features

- **Passwordless Email OTP Authentication:** Secure 6-digit One-Time Passwords hashed with `SHA-256`, enforced with a 5-minute TTL, replay protection (`is_used`), and signed **JWT Bearer tokens**.
- **Role-Based Access Control (RBAC):** Strict separation between `EMPLOYEE` and `MANAGER` roles across endpoints and service-layer operations.
- **Automated Expense Policy Engine:** Clean service-layer business rules handling auto-approval thresholds, mandatory receipt validation, monthly spending caps, and self-approval prevention.
- **Asynchronous Task Queueing:** Non-blocking email notifications powered by **Celery Workers** and **Redis**, keeping API response times under `50ms`.
- **Scheduled Cron Digests:** Automated daily pending-claim reminders triggered via **Celery Beat**.
- **Containerized Multi-Service Environment:** Full 6-container ecosystem orchestrated with **Docker Compose**, including **Mailpit** for local SMTP inspection.

---

## System Architecture

SmartExpense separates synchronous database transactions (**FastAPI + PostgreSQL**) from asynchronous background processing (**Redis + Celery + Mailpit SMTP**):

```mermaid
flowchart LR
    Client["Browser / Client<br/>(Swagger UI / Frontend)"] -->|1. HTTP REST| API["FastAPI Server<br/>(REST API & Business Logic)"]
    API <-->|2. SQL R/W| DB[("PostgreSQL 16<br/>(Primary Database)")]
    API -->|3. Push Task| Redis[("Redis 7 Broker<br/>(Task Queue)")]
    Beat["Celery Beat<br/>(Cron Scheduler)"] -->|Enqueue Daily Digest| Redis
    Redis -->|4. Pop Task| Worker["Celery Worker<br/>(Async Background Tasks)"]
    Worker -->|5. SMTP| Mailpit["Mailpit / SMTP<br/>(Email Inbox UI)"]

    style API fill:#e6f4ea,stroke:#009688,stroke-width:2px,color:#004d40
    style DB fill:#eef2ff,stroke:#4169e1,stroke-width:2px,color:#1e3a8a
    style Redis fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#78350f
    style Worker fill:#f3f4f6,stroke:#374151,stroke-width:2px,color:#111827
    style Beat fill:#f3f4f6,stroke:#374151,stroke-width:2px,color:#111827
    style Mailpit fill:#ecfdf5,stroke:#059669,stroke-width:2px,color:#065f46
```

---

## End-to-End Request & Email Sequence Flow

From passwordless OTP login to expense submission and manager approval:

```mermaid
sequenceDiagram
    autonumber
    actor Employee
    participant FastAPI
    participant PostgreSQL
    participant CeleryMail as Celery + Mailpit
    actor Manager

    Employee->>FastAPI: POST /api/v1/auth/request-otp
    FastAPI->>PostgreSQL: Save SHA-256 OTP hash + 5m TTL
    FastAPI-->>CeleryMail: Queue OTP Email (Async)
    FastAPI-->>Employee: 202 Accepted (<50ms)

    Employee->>FastAPI: POST /api/v1/auth/verify-otp
    FastAPI->>PostgreSQL: Validate hash, expiry & mark is_used=True
    FastAPI-->>Employee: 200 OK (JWT Bearer Token)

    Employee->>FastAPI: POST /api/v1/expenses (Submit Claim)
    FastAPI->>PostgreSQL: Run Policy Rules & Save Claim
    FastAPI-->>CeleryMail: Queue Manager Alert Email
    FastAPI-->>Employee: 201 Created

    Manager->>FastAPI: PATCH /api/v1/expenses/{id}/decision (APPROVED)
    FastAPI->>PostgreSQL: Verify RBAC & Update Claim Status
    FastAPI-->>CeleryMail: Queue Employee Decision Notice
    FastAPI-->>Manager: 200 OK
```

---

## Tech Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Backend Framework** | Python 3.11+, FastAPI, Pydantic v2 | High-performance async REST API, request validation, OpenAPI/Swagger docs |
| **Database & ORM** | PostgreSQL 16, SQLAlchemy 2.0, Alembic | Relational persistence, async/sync session management, schema migrations |
| **Task Queue & Broker** | Celery, Redis 7 | Distributed background task execution, retries, and periodic Cron scheduling |
| **Authentication** | SHA-256 OTP, JWT (Bearer) | Passwordless email verification and stateless role-based authorization |
| **Email Testing** | Mailpit (SMTP) | Local SMTP server and web inbox UI for testing transactional emails |
| **Containerization** | Docker, Docker Compose | Multi-container orchestration across API, DB, Redis, Worker, Beat, and Mailpit |

---

## Core Business Logic & Policy Rules

All domain rules are decoupled from HTTP routes inside `app/services/expense_service.py`:

1. **Auto-Approval Threshold:** Claims strictly under `$50.00` in the `MEALS_OR_SUPPLIES` category are immediately saved with status `APPROVED` without requiring manager review.
2. **Mandatory Receipt Policy:** Any claim exceeding `$100.00` must include a valid `receipt_url`; otherwise, the service raises an error returning `HTTP 400 Bad Request`.
3. **Monthly Spending Cap:** Before persisting a claim, the service sums the employee's non-rejected expenses for the current calendar month. If the new total exceeds `$2,000.00`, submission is rejected with `HTTP 400 Bad Request`.
4. **Self-Approval Prevention:** Users with the `MANAGER` role are blocked from approving or rejecting their own claims (`expense.user_id == current_user.id`), returning `HTTP 403 Forbidden`.

---

## Database Schema

Managed via **SQLAlchemy 2.0** models and **Alembic** migrations:

| Table | Key Columns | Description |
| :--- | :--- | :--- |
| `users` | `id` (UUID, PK), `email` (Unique), `full_name`, `role` (`EMPLOYEE` \| `MANAGER`), `is_verified`, `created_at` | Stores employee and manager profiles; `is_verified` flips to `true` after first valid OTP login. |
| `otp_codes` | `id` (UUID, PK), `email` (Indexed), `code_hash`, `expires_at`, `is_used` | Stores SHA-256 hashed 6-digit OTPs with a 5-minute expiration window and single-use flag. |
| `expenses` | `id` (UUID, PK), `user_id` (FK), `amount` (`NUMERIC(10,2)`), `category`, `description`, `receipt_url`, `status`, `reviewed_by` (FK), `manager_note`, `created_at` | Tracks expense claims, lifecycle statuses (`PENDING`, `APPROVED`, `REJECTED`), and full audit trail. |

---

## REST API Specification

Interactive Swagger documentation is available automatically at `/docs` once running.

| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/auth/register` | Public | Register a new `EMPLOYEE` or `MANAGER` account. |
| `POST` | `/api/v1/auth/request-otp` | Public | Generate a 6-digit OTP, store hash, and enqueue email via Celery (`202 Accepted`). |
| `POST` | `/api/v1/auth/verify-otp` | Public | Validate OTP and return a signed JWT Bearer token (`200 OK`). |
| `POST` | `/api/v1/expenses` | Authenticated | Submit an expense claim, enforce policy rules, and trigger manager alert. |
| `GET` | `/api/v1/expenses` | Authenticated | List paginated claims (employees see their own; managers see all). |
| `PATCH` | `/api/v1/expenses/{id}/decision` | Manager Only | Approve or reject a `PENDING` claim with notes and notify the employee. |
| `GET` | `/api/v1/health` | Public | Health check verifying live PostgreSQL and Redis broker connectivity. |

---

## Celery Background Tasks & Cron Jobs

Defined in `app/worker/tasks.py` to prevent SMTP latency from blocking API threads:

| Task Function | Trigger | Behavior & Reliability |
| :--- | :--- | :--- |
| `send_otp_email(email, code)` | `POST /auth/request-otp` | Delivers 6-digit OTP code; configured with `max_retries=3` and 10s backoff on SMTP failure. |
| `notify_manager_new_claim(expense_id)` | `POST /expenses` (`PENDING`) | Fetches claim details from PostgreSQL and emails managers a summary for review. |
| `notify_employee_decision(expense_id)` | `PATCH /expenses/{id}/decision` | Sends approval or rejection notice including the reviewer's `manager_note`. |
| `send_daily_pending_digest()` | **Celery Beat** (`09:00 AM` daily) | Queries claims pending for `> 48 hours` and sends a consolidated reminder email. |

---

## Project Structure

```text
smartexpense/
├── app/
│   ├── main.py                 # FastAPI entry point & router registration
│   ├── config.py               # Pydantic BaseSettings environment configuration
│   ├── database.py             # SQLAlchemy 2.0 engine & SessionLocal dependency
│   ├── models.py               # User, OTPCode, and Expense ORM models
│   ├── schemas.py              # Pydantic v2 request & response schemas
│   ├── services/
│   │   ├── auth_service.py     # OTP generation, SHA-256 hashing, JWT signing
│   │   └── expense_service.py  # Core expense policy & approval business rules
│   ├── routers/
│   │   ├── auth.py             # /api/v1/auth endpoints
│   │   └── expenses.py         # /api/v1/expenses endpoints
│   └── worker/
│       ├── celery_app.py       # Celery instance & Beat schedule configuration
│       └── tasks.py            # Asynchronous SMTP email tasks
├── Dockerfile                  # Shared Python 3.11-slim image for API, Worker & Beat
├── docker-compose.yml          # Orchestrates API, PostgreSQL, Redis, Worker, Beat & Mailpit
├── requirements.txt            # Python dependencies
└── .env.example                # Environment variables template
```

---

## Quick Start with Docker Compose

### 1. Clone the Repository

```bash
git clone https://github.com/<your-username>/smartexpense-fastapi-celery.git
cd smartexpense-fastapi-celery
```

### 2. Configure Environment Variables

```bash
cp .env.example .env
```

### 3. Build and Launch All Containers

```bash
docker compose up --build
```

### 4. Access Services

- **Swagger UI (Interactive API Docs):** [http://localhost:8000/docs](http://localhost:8000/docs)
- **Mailpit Web Inbox (View OTP & Alert Emails):** [http://localhost:8025](http://localhost:8025)
- **Health Check Endpoint:** [http://localhost:8000/api/v1/health](http://localhost:8000/api/v1/health)

### 5. Monitor Real-Time API & Worker Logs

```bash
docker compose logs -f api worker
```

---

## Engineering Best Practices Implemented

- **Commit Before Queueing:** `db.commit()` always executes before `.delay()` so Celery workers never query uncommitted database rows.
- **Primitive Task Serialization:** Only primitive UUID strings (`str(expense.id)`) are passed to Celery tasks rather than SQLAlchemy ORM instances.
- **Zero-Plaintext OTP Storage:** All OTPs are hashed with `hashlib.sha256` prior to database persistence and invalidated immediately upon verification.
- **Thin Routers, Rich Services:** HTTP routing, Pydantic validation, and business rule enforcement are cleanly separated for maintainability and unit testing.
