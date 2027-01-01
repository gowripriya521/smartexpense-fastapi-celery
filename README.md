# 💳 SmartExpense | FastAPI, Celery, Redis, PostgreSQL & Docker                
                                                    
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

- [Overview](#overview)
- [Architecture](#architecture)
- [Expense & Approval Workflow](#expense--approval-workflow)
- [Technology Stack](#technology-stack)
- [Key Features](#key-features)
- [Core Business Logic & Policy Rules](#core-business-logic--policy-rules)
- [Database Schema](#database-schema)
- [Prerequisites](#prerequisites)
- [Getting Started with Docker Compose](#getting-started-with-docker-compose)
- [API Documentation](#api-documentation)
- [Example API Requests](#example-api-requests)
- [Celery Task & Beat Orchestration](#celery-task--beat-orchestration)
- [Project Structure](#project-structure)
- [Engineering Best Practices & Learning Outcomes](#engineering-best-practices--learning-outcomes)
- [Future Improvements](#future-improvements)
- [Keywords](#keywords)

## Overview

**SmartExpense** demonstrates how modern SaaS backends keep HTTP request-response cycles fast (`<50ms`) by decoupling database transactions from slow network I/O like SMTP email delivery.

1. **Passwordless Login:** Employees and managers request a 6-digit One-Time Password (OTP) via email, verified against a `SHA-256` hash to issue a signed JWT Bearer token.
2. **Policy-Validated Claims:** Employees submit work expenses (`POST /api/v1/expenses`). FastAPI validates payloads via Pydantic v2 and evaluates four automated company policy rules in the service layer.
3. **Database Persistence First:** Validated claims are committed to **PostgreSQL 16** via **SQLAlchemy 2.0** before any background tasks are queued.
4. **Non-Blocking Notifications:** FastAPI pushes primitive task payloads (`expense_id`, `email`) to **Redis**, returning an immediate HTTP response while **Celery Workers** dispatch transactional emails through **Mailpit SMTP**.
5. **Automated Cron Digests:** **Celery Beat** runs daily scheduled checks to remind managers of claims pending for over 48 hours.

## Architecture

### High-level system architecture

```mermaid
%%{init: {'theme': 'dark', 'themeVariables': { 'darkMode': true, 'background': '#0d1117', 'lineColor': '#38bdf8', 'textColor': '#f8fafc', 'clusterBkg': '#161b22', 'clusterBorder': '#30363d' }}}%%
flowchart TD
    classDef clientBox fill:#0c2d48,stroke:#38bdf8,stroke-width:2px,color:#f0f9ff,rx:8,ry:8;
    classDef gatewayBox fill:#082f49,stroke:#06b6d4,stroke-width:2px,color:#ecfeff,rx:8,ry:8;
    classDef dbBox fill:#172554,stroke:#60a5fa,stroke-width:2px,color:#eff6ff,rx:8,ry:8;
    classDef brokerBox fill:#1e1b4b,stroke:#818cf8,stroke-width:2px,color:#eef2ff,rx:8,ry:8;
    classDef workerBox fill:#064e3b,stroke:#10b981,stroke-width:2px,color:#ecfdf5,rx:8,ry:8;
    classDef mailBox fill:#451a03,stroke:#f59e0b,stroke-width:2px,color:#fffbeb,rx:8,ry:8;

    subgraph ClientLayer ["🌐 Client Layer"]
        Client["👤 Employee & Manager Clients<br/>• Swagger UI (/docs) / Frontend<br/>• JWT Bearer Auth & Expense Claims"]:::clientBox
    end

    subgraph IngestionGateway ["⚡ REST API & Policy Engine"]
        API["🚀 FastAPI Server<br/>• Pydantic v2 Validation & RBAC<br/>• Expense Policy Rules Engine<br/>• Non-Blocking Task Dispatcher"]:::gatewayBox
    end

    subgraph RelationalStorage ["🗄️ Relational Persistence"]
        DB[("🐘 PostgreSQL 16<br/>• Users, SHA-256 OTPs & Expenses<br/>• SQLAlchemy 2.0 + Alembic")]:::dbBox
    end

    subgraph MessageBroker ["📦 Message Broker & Scheduler"]
        Redis[("⚡ Redis 7 Broker<br/>• Celery Task Queue<br/>• Decoupled Async Messaging")]:::brokerBox
        Beat["⏰ Celery Beat (Cron)<br/>• Daily 9:00 AM Pending Digest"]:::brokerBox
    end

    subgraph AsyncExecution ["⚙️ Async Execution & SMTP"]
        Worker["🧵 Celery Worker<br/>• Retries (max_retries=3, 10s backoff)<br/>• Renders & Sends Transactional Emails"]:::workerBox
        Mailpit["📬 Mailpit SMTP Server<br/>• Port 1025 (SMTP) / 8025 (Inbox UI)"]:::mailBox
    end

    Client -->|"1. HTTP REST + JWT"| API
    API <-->|"2. SQL R/W (Commit First)"| DB
    API -->|"3. Push Primitive IDs (.delay)"| Redis
    Beat -->|"Schedule Periodic Task"| Redis
    Redis -->|"4. Pop Queued Task"| Worker
    Worker <-->|"Fetch Claim Details"| DB
    Worker -->|"5. Deliver Email via SMTP"| Mailpit
    API -->|"6. Fast JSON Response (<50ms)"| Client
```

**Component responsibilities**

| Component | Responsibility |
| :--- | :--- |
| **FastAPI** | Validates payloads with Pydantic v2, enforces JWT RBAC, executes expense policy rules, and enqueues background jobs. |
| **PostgreSQL 16** | Stores relational data (`users`, `otp_codes`, `expenses`) with ACID guarantees via SQLAlchemy 2.0 and Alembic. |
| **Redis 7** | Acts as the high-throughput Celery message broker decoupling HTTP endpoints from SMTP latency. |
| **Celery Worker** | Consumes queued email tasks asynchronously with automatic retry backoff (`max_retries=3`). |
| **Celery Beat** | Triggers periodic cron tasks such as the daily 9:00 AM reminder for claims pending over 48 hours. |
| **Mailpit (SMTP)** | Captures outbound OTP codes, manager alerts, and approval notices in a local web inbox UI (`localhost:8025`). |
| **Docker Compose** | Orchestrates all 6 containerized services on an isolated internal virtual DNS network. |

### Detailed authentication & expense approval workflow

The lifecycle combines synchronous rule evaluation and PostgreSQL commits with asynchronous Celery notifications:

```mermaid
%%{init: {'theme': 'dark', 'themeVariables': { 'darkMode': true, 'background': '#0d1117', 'lineColor': '#38bdf8', 'textColor': '#f8fafc', 'clusterBkg': '#161b22', 'clusterBorder': '#30363d' }}}%%
flowchart TD
    classDef auth fill:#082f49,stroke:#06b6d4,stroke-width:2px,color:#ecfeff,rx:8,ry:8;
    classDef rules fill:#3b0764,stroke:#c084fc,stroke-width:2px,color:#faf5ff,rx:8,ry:8;
    classDef decision fill:#1e1b4b,stroke:#818cf8,stroke-width:2px,color:#eef2ff,rx:8,ry:8;
    classDef worker fill:#064e3b,stroke:#10b981,stroke-width:2px,color:#ecfdf5,rx:8,ry:8;
    classDef smtp fill:#451a03,stroke:#f59e0b,stroke-width:2px,color:#fffbeb,rx:8,ry:8;

    subgraph Auth_Flow ["🔐 Stage 1: Passwordless OTP Authentication"]
        ReqOTP["POST /auth/request-otp<br/>• Generate 6-Digit Code"]:::auth
        HashOTP["Store SHA-256 Hash + 5m TTL<br/>• Commit to PostgreSQL"]:::auth
        VerifyOTP["POST /auth/verify-otp<br/>• Mark is_used=True → Issue JWT"]:::auth
        ReqOTP --> HashOTP --> VerifyOTP
    end

    subgraph Policy_Engine ["⚖️ Stage 2: Expense Policy Evaluation (POST /expenses)"]
        Submit["Employee Submits Claim + JWT"]:::rules
        CapCheck{"Monthly Spend<br/>> $2,000?"}:::rules
        ReceiptCheck{"Amount > $100<br/>& No Receipt?"}:::rules
        AutoCheck{"Category MEALS/SUPPLIES<br/>& Amount < $50?"}:::rules
        Reject400["❌ HTTP 400 Bad Request"]:::rules
        AutoApprove["✅ Save Status: APPROVED"]:::rules
        SavePending["⏳ Save Status: PENDING"]:::rules

        Submit --> CapCheck
        CapCheck -->|"Yes"| Reject400
        CapCheck -->|"No"| ReceiptCheck
        ReceiptCheck -->|"Yes"| Reject400
        ReceiptCheck -->|"No"| AutoCheck
        AutoCheck -->|"Yes"| AutoApprove
        AutoCheck -->|"No"| SavePending
    end

    subgraph Manager_Review ["👔 Stage 3: Manager Decision (PATCH /expenses/{id}/decision)"]
        Review["Manager Submits Decision"]:::decision
        SelfCheck{"Self-Approval?<br/>user_id == manager_id"}:::decision
        Forbid403["🚫 HTTP 403 Forbidden"]:::decision
        UpdateStatus["Update APPROVED / REJECTED<br/>• Commit Audit Trail"]:::decision

        Review --> SelfCheck
        SelfCheck -->|"Yes"| Forbid403
        SelfCheck -->|"No"| UpdateStatus
    end

    subgraph Celery_Async ["⚙️ Stage 4: Celery Background Workers & SMTP"]
        TaskOTP["send_otp_email<br/>• max_retries=3, 10s backoff"]:::worker
        TaskMgr["notify_manager_new_claim<br/>• Sends Review Summary"]:::worker
        TaskEmp["notify_employee_decision<br/>• Sends Status + Manager Note"]:::worker
        TaskCron["⏰ send_daily_pending_digest<br/>• Claims > 48h Pending"]:::worker
        Inbox["📬 Mailpit Web Inbox (:8025)"]:::smtp

        TaskOTP & TaskMgr & TaskEmp & TaskCron --> Inbox
    end

    VerifyOTP --> Submit
    HashOTP -. "Enqueue Async" .-> TaskOTP
    SavePending -. "Enqueue Async" .-> TaskMgr
    SavePending --> Review
    UpdateStatus -. "Enqueue Async" .-> TaskEmp
```

## Expense & Approval Workflow

| Stage | Endpoint / Trigger | What happens |
| :--- | :--- | :--- |
| **1. OTP Request** | `POST /api/v1/auth/request-otp` | Generates a 6-digit OTP, stores its `SHA-256` hash with a 5-minute TTL, and queues `send_otp_email` (`202 Accepted`). |
| **2. OTP Verify** | `POST /api/v1/auth/verify-otp` | Verifies hash and expiration, flips `is_used = True` to prevent replay attacks, and returns a signed JWT token. |
| **3. Claim Submit** | `POST /api/v1/expenses` | Evaluates spending caps, receipt rules, and auto-approval thresholds; commits to PostgreSQL and alerts managers if `PENDING`. |
| **4. Manager Review** | `PATCH /api/v1/expenses/{id}/decision` | Prevents self-approval (`HTTP 403`), updates claim status with manager notes, and emails the employee. |
| **5. Daily Digest** | **Celery Beat (`09:00 AM`)** | Queries claims stuck in `PENDING` for over 48 hours and dispatches a consolidated reminder email. |

## Technology Stack

- **Language:** Python 3.11+
- **API Framework:** FastAPI + Pydantic v2
- **ASGI Server:** Uvicorn
- **Database & ORM:** PostgreSQL 16, SQLAlchemy 2.0, Alembic
- **Task Queue & Scheduler:** Celery + Celery Beat
- **Message Broker:** Redis 7
- **Authentication & Security:** SHA-256 OTP Hashing, JWT Bearer Tokens (`RBAC`)
- **Email Testing:** Mailpit (Local SMTP & Web Inbox UI)
- **Containerization:** Docker & Docker Compose (6-container stack)

## Key Features

- **Non-blocking REST API:** Returns `202 Accepted` on OTP requests in `<50ms` by offloading SMTP calls to Celery workers.
- **Passwordless Email OTP Auth:** Zero plaintext OTP storage (`hashlib.sha256`), single-use enforcement, and 5-minute expiration windows.
- **Role-Based Access Control (RBAC):** Distinct permissions for `EMPLOYEE` and `MANAGER` accounts across routes and service logic.
- **Service-Layer Policy Engine:** Clean separation of HTTP routing (`app/routers/`) and domain business rules (`app/services/`).
- **Fault-Tolerant Background Jobs:** Configured with `max_retries=3` and 10-second backoff for transient SMTP failures.
- **Scheduled Cron Jobs:** Automated daily pending-claim reminders powered by Celery Beat.
- **One-Command Multi-Container Setup:** Runs FastAPI, PostgreSQL, Redis, Celery Worker, Celery Beat, and Mailpit via `docker compose up --build`.

## Core Business Logic & Policy Rules

Implemented inside `app/services/expense_service.py`:

1. **Auto-Approval Threshold:** Claims strictly under `$50.00` in the `MEALS_OR_SUPPLIES` category are immediately saved as `APPROVED` without manager intervention.
2. **Mandatory Receipt Policy:** Claims greater than `$100.00` require a valid `receipt_url`; otherwise, the API returns `HTTP 400 Bad Request`.
3. **Monthly Spending Cap:** Sums the employee's non-rejected claims for the current calendar month; if the new total exceeds `$2,000.00`, submission is rejected with `HTTP 400 Bad Request`.
4. **Self-Approval Prevention:** Users with the `MANAGER` role cannot approve or reject their own claims (`expense.user_id == current_user.id`), returning `HTTP 403 Forbidden`.

## Database Schema

| Table | Key Columns | Description |
| :--- | :--- | :--- |
| `users` | `id` (UUID, PK), `email` (Unique), `full_name`, `role` (`EMPLOYEE` \| `MANAGER`), `is_verified`, `created_at` | Stores employee and manager accounts; `is_verified` flips to `true` after first valid OTP login. |
| `otp_codes` | `id` (UUID, PK), `email` (Indexed), `code_hash`, `expires_at`, `is_used` | Stores `SHA-256` hashed 6-digit OTPs with a 5-minute TTL and replay protection. |
| `expenses` | `id` (UUID, PK), `user_id` (FK), `amount` (`NUMERIC(10,2)`), `category`, `description`, `receipt_url`, `status`, `reviewed_by` (FK), `manager_note`, `created_at` | Tracks expense claims, lifecycle statuses (`PENDING`, `APPROVED`, `REJECTED`), and audit history. |

## Prerequisites

- **Docker** and **Docker Compose** (recommended for single-command startup)
- Or for local execution: **Python 3.11+**, **PostgreSQL 16**, **Redis 7**, and **Mailpit**

## Getting Started with Docker Compose

### 1. Clone the repository

```bash
git clone https://github.com/<your-username>/smartexpense-fastapi-celery.git
cd smartexpense-fastapi-celery
```

### 2. Configure environment variables

```bash
cp .env.example .env
```

### 3. Build and start the 6-container stack

```bash
docker compose up --build
```

### 4. Open Swagger UI & Mailpit Inbox

- **Interactive Swagger API Docs:** `http://localhost:8000/docs`
- **Mailpit Web Inbox (Inspect OTP & Alert Emails):** `http://localhost:8025`
- **System Health Check:** `http://localhost:8000/api/v1/health`

### 5. Monitor live API and Celery worker logs

```bash
docker compose logs -f api worker
```

## API Documentation

| Method | Endpoint | Access Level | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/auth/register` | Public | Register a new `EMPLOYEE` or `MANAGER` account. |
| `POST` | `/api/v1/auth/request-otp` | Public | Generate a 6-digit OTP and enqueue email delivery (`202 Accepted`). |
| `POST` | `/api/v1/auth/verify-otp` | Public | Validate OTP and return a signed JWT Bearer token (`200 OK`). |
| `POST` | `/api/v1/expenses` | Authenticated | Submit a claim, enforce policy rules, and trigger manager alert. |
| `GET` | `/api/v1/expenses` | Authenticated | List paginated claims (employees see own; managers see all). |
| `PATCH` | `/api/v1/expenses/{id}/decision` | Manager Only | Approve or reject a `PENDING` claim and notify the employee. |
| `GET` | `/api/v1/health` | Public | Verify live connectivity to PostgreSQL and Redis. |

## Example API Requests

**1. Register an employee:**

```bash
curl -X POST "http://localhost:8000/api/v1/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "alex@company.com",
    "full_name": "Alex Rivera",
    "role": "EMPLOYEE"
  }'
```

**2. Request a passwordless login OTP:**

```bash
curl -X POST "http://localhost:8000/api/v1/auth/request-otp" \
  -H "Content-Type: application/json" \
  -d '{"email": "alex@company.com"}'
```

*(Check `http://localhost:8025` in Mailpit to copy your 6-digit OTP code.)*

**3. Verify OTP to obtain JWT Bearer token:**

```bash
curl -X POST "http://localhost:8000/api/v1/auth/verify-otp" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "alex@company.com",
    "otp": "482910"
  }'
```

**4. Submit an expense claim:**

```bash
curl -X POST "http://localhost:8000/api/v1/expenses" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <YOUR_JWT_TOKEN>" \
  -d '{
    "amount": 145.50,
    "category": "TRAVEL",
    "description": "Airport taxi for client onboarding workshop",
    "receipt_url": "https://storage.example.com/receipts/taxi-01.pdf"
  }'
```

**5. Approve an expense claim (Manager JWT required):**

```bash
curl -X PATCH "http://localhost:8000/api/v1/expenses/<EXPENSE_ID>/decision" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <MANAGER_JWT_TOKEN>" \
  -d '{
    "status": "APPROVED",
    "manager_note": "Approved per client travel policy."
  }'
```

## Celery Task & Beat Orchestration

| Celery Feature / Task | Trigger | Role in SmartExpense |
| :--- | :--- | :--- |
| `send_otp_email(email, code)` | `POST /auth/request-otp` | Sends 6-digit login code asynchronously with `max_retries=3` and 10s backoff. |
| `notify_manager_new_claim(expense_id)` | `POST /expenses` (`PENDING`) | Queries PostgreSQL by primitive UUID and emails managers a claim summary. |
| `notify_employee_decision(expense_id)` | `PATCH /expenses/{id}/decision` | Notifies the employee of approval/rejection along with the manager's note. |
| `send_daily_pending_digest()` | **Celery Beat** (`09:00 AM` daily) | Periodic cron task alerting managers about claims pending for `> 48 hours`. |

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
├── .env.example                # Environment variables template
└── README.md
```

## Engineering Best Practices & Learning Outcomes

- **Commit Before Queueing:** Always execute `db.commit()` before calling `.delay()` so Celery workers never query uncommitted rows.
- **Primitive Task Serialization:** Pass primitive string UUIDs (`str(expense.id)`) rather than SQLAlchemy ORM objects into Celery tasks.
- **Zero-Plaintext OTP Hygiene:** Hash OTPs with `SHA-256`, enforce 5-minute TTLs, and invalidate codes (`is_used = True`) immediately on verification.
- **Docker Internal DNS Networking:** Services communicate across containers via service hostnames (`db:5432`, `redis:6379`, `mailpit:1025`).
- **Service-Layer Separation:** Keeps FastAPI routers thin and business policy rules isolated and testable.

## Future Improvements

- Add automated unit and integration test suites using `pytest` and `httpx`.
- Integrate cloud object storage (AWS S3 / MinIO) for direct receipt file uploads instead of URL strings.
- Add Flower (`celery-flower`) to the Docker Compose stack for real-time Celery worker and queue monitoring.
- Export monthly approved expense reports as downloadable CSV/PDF summaries.

## Keywords

`Expense Management API` · `FastAPI Project` · `Python Backend Engineering` · `Celery Task Queue` · `Celery Beat Cron` · `Redis Message Broker` · `PostgreSQL SQLAlchemy 2.0` · `Passwordless OTP Authentication` · `JWT RBAC` · `Asynchronous Processing` · `Docker Compose Microservices` · `REST API` · `Mailpit SMTP`

⭐ **If you find this project useful, consider giving the repository a star!**
