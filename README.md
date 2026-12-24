# NDR Rescue AI

An AI-powered delivery recovery platform designed to reduce Non-Delivery Reports (NDRs) and Return-to-Origin (RTO) shipments through multilingual customer conversations and reliable TMS integration.

Developed for India AI Open – Round 2.

## Problem Statement

Failed deliveries increase operational workload, logistics costs and customer dissatisfaction. Traditional NDR recovery relies heavily on manual customer calls and spreadsheets.

NDR Rescue AI aims to automate this process through intelligent customer communication, validated delivery preferences and reliable shipment updates.

## Proposed Solution

The platform retrieves failed delivery events from the Dellivery TMS, communicates with customers through a WhatsApp-style chat interface, collects delivery preferences and performs validated TMS write-backs.

An operations dashboard will allow human operators to monitor conversations, track recovery metrics and take over when necessary.

## System Architecture

```mermaid
flowchart TD
    A[Dellivery TMS] <--> B[Reliable TMS Client]
    B <--> C[FastAPI Backend]
    C <--> D[Supabase PostgreSQL]
    C <--> E[AI Conversation Agent]
    E --> F[Safety and Validation]
    C <--> G[WhatsApp Style Web Chat]
    C <--> H[Operations Dashboard]
```

The diagram represents the proposed final architecture. Implementation status is listed below.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| HTTP Client | HTTPX |
| Database | PostgreSQL, Supabase |
| ORM | SQLAlchemy |
| Database Driver | Psycopg 3 |
| Configuration | Pydantic Settings |
| Testing | Pytest, Pytest-asyncio |
| Frontend (planned) | React, Vite, Tailwind CSS |
| AI Agent (planned) | LLM and deterministic state machine |
| Version Control | Git and GitHub |

## Features and Implementation Status

### Reliable TMS Integration

- [x] Bearer token authentication
- [x] NDR event retrieval
- [x] Shipment details retrieval
- [x] Automatic pagination
- [x] Exponential backoff with jitter
- [x] HTTP 429 Retry-After handling
- [x] Network failure retries
- [x] Rate limiting per API key
- [x] Idempotency header support
- [ ] Live write-back verification
- [ ] Persistent action recovery

### Multilingual AI Agent

- [ ] English
- [ ] Hindi
- [ ] Hinglish
- [ ] Tamil
- [ ] Reason-specific conversations
- [ ] Delivery rescheduling
- [ ] Address correction
- [ ] Prepaid conversion
- [ ] Customer confirmation
- [ ] Reminder handling

### Database and Security

- [x] Supabase PostgreSQL integration
- [x] Six relational database tables
- [x] Unique idempotency constraints
- [x] Row Level Security
- [x] Environment-based secret management
- [ ] Application-level tenant authorization
- [ ] PII masking
- [ ] STOP opt-out handling
- [ ] Agent safety guardrails

### Operations and Evaluation

- [ ] WhatsApp-style web chat
- [ ] Operations dashboard
- [ ] Human takeover
- [ ] Shipment activity timeline
- [ ] Recovery metrics
- [ ] Mandatory evaluation endpoints
- [ ] Pincode serviceability validation (bonus)
- [ ] Production deployment

## NDR Data Analysis

A live TMS sandbox pagination test conducted on 24 December 2026 retrieved 2,000 open NDR events.

| NDR Reason | Count | Percentage |
|---|---:|---:|
| CUSTOMER_NOT_REACHABLE | 757 | 37.85% |
| ADDRESS_ISSUE | 462 | 23.10% |
| FUTURE_DELIVERY_REQUESTED | 270 | 13.50% |
| CUSTOMER_REFUSED | 266 | 13.30% |
| COD_NOT_READY | 245 | 12.25% |
| Total | 2,000 | 100% |

Customer unavailability and address issues represent 60.95% of the observed NDR events.

## Project Structure

```text
ndr-rescue-ai/
├── backend/
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── models.py
│   ├── init_db.py
│   ├── rate_limiter.py
│   ├── tms_client.py
│   ├── test_connection.py
│   ├── test_pagination.py
│   ├── test_tms_client.py
│   ├── test_database.py
│   ├── pytest.ini
│   └── requirements.txt
├── frontend/
├── docs/
│   ├── discovery.md
│   └── testing.md
├── .env.example
├── .gitignore
├── ARCHITECTURE.md
└── README.md
```

## Installation and Setup

### Prerequisites

- Python
- Git
- PostgreSQL or Supabase account
- Dellivery TMS sandbox API key

### Step 1: Clone the Repository

Clone this repository using its GitHub URL and open the project directory.

### Step 2: Create a Virtual Environment

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Step 3: Install Dependencies

```powershell
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables

Create a root-level `.env` file using `.env.example`.

```powershell
cd ..
Copy-Item .env.example .env
```

Configure the following variables:

```env
TMS_BASE_URL=https://d2fx6o52qv8n2b.cloudfront.net
TMS_API_KEY=
TMS_RATE_LIMIT=30
TMS_MAX_RETRIES=5
TMS_TIMEOUT_SECONDS=30
DATABASE_URL=
EVAL_MODE=false
```

Use a PostgreSQL connection string compatible with SQLAlchemy and Psycopg 3.

Never commit the actual `.env` file, API keys or database credentials.

### Step 5: Initialize the Database

```powershell
cd backend
python init_db.py
```

The initialization script creates the following tables:

| Table | Purpose |
|---|---|
| shipments | Shipment information |
| ndr_events | Failed delivery events |
| conversations | Conversation state |
| messages | Conversation messages |
| tms_actions | TMS write-back actions |
| audit_logs | Masked operational activity |

### Step 6: Start the Backend

```powershell
python -m uvicorn main:app --reload
```

Backend URLs:

- API: http://127.0.0.1:8000
- Health check: http://127.0.0.1:8000/health
- Swagger documentation: http://127.0.0.1:8000/docs

## Testing

Run the following commands from the backend directory.

### Live TMS Connection Test

```powershell
python test_connection.py
```

### Full Pagination Test

```powershell
python test_pagination.py
```

### Automated Tests

```powershell
python -m pytest test_tms_client.py test_database.py -v
```

Database tests require a configured and initialized PostgreSQL database. The pagination test uses the current sandbox dataset.

### Latest Verified Results

| Metric | Result |
|---|---|
| Automated tests | 14 passed |
| Failed tests | 0 |
| Test success rate | 100% |
| Test execution time | 8.12 seconds |
| NDR events retrieved | 2,000 |
| Unique NDR IDs | 2,000 |
| Duplicate records | 0 |
| Pagination execution time | 65.85 seconds |
| Required database tables | 6 |

Retry behavior, rate limiting and idempotency header reuse were tested using simulated HTTP responses. Live TMS write-back and end-to-end conversation testing remain pending.

## Security and Privacy

Current security foundations include:

- Environment-based credential management.
- Masked configuration secrets.
- Disabled SQL parameter exposure in SQLAlchemy errors.
- Database Row Level Security.
- Restricted anonymous database table access.
- Unique idempotency constraints.

Planned safeguards include PII masking, tenant authorization, opt-out handling, customer confirmation and deterministic validation of AI-generated actions.

The agent will not offer unauthorized refunds, discounts or delivery promises.

## Documentation

- [Discovery Note](docs/discovery.md)
- [Testing Report](docs/testing.md)
- [System Architecture](ARCHITECTURE.md)

## Development Roadmap

| Date | Focus |
|---|---|
| 24 December 2026 | Backend foundation, TMS integration, database and tests |
| 25 December 2026 | AI agent, safety, write-back and evaluation endpoints |
| 26 December 2026 | Frontend, operations dashboard and deployment |
| 27 December 2026 | End-to-end testing, walkthrough and submission |

## AI Usage Disclosure

ChatGPT was used for architecture planning, code generation, debugging, test design and documentation assistance.

The developer executes and verifies the implementation locally and is responsible for reviewing, understanding and explaining the generated code.

## Current Project Status

Under active development.

The backend foundation, live TMS read integration and database schema have been implemented and tested. The multilingual agent, frontend, live write-back verification and production deployment are pending.