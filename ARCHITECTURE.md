# NDR Rescue AI – System Architecture

## 1. Overview

NDR Rescue AI is a delivery recovery platform designed to reduce failed deliveries by communicating with customers, collecting structured delivery preferences and updating the Dellivery TMS.

## 2. Technology Stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI |
| HTTP Integration | HTTPX |
| ORM | SQLAlchemy |
| Database Driver | Psycopg 3 |
| Database | PostgreSQL, Supabase |
| Testing | Pytest, Pytest-asyncio |
| Frontend (planned) | React, Vite, Tailwind CSS |
| AI Agent (planned) | LLM with deterministic state machine |
| Version Control | Git, GitHub |

## 3. System Architecture

```mermaid
flowchart TD
    A[Dellivery TMS] <--> B[Reliable TMS Client]
    B <--> C[FastAPI Backend]
    C <--> D[PostgreSQL Database]
    C <--> E[AI Conversation Agent - Planned]
    E --> F[Safety and Validation - Planned]
    C <--> G[WhatsApp Style Chat - Planned]
    C <--> H[Operations Dashboard - Planned]
```

## 4. TMS Integration

The TMS client supports:

- Bearer token authentication.
- Sliding-window rate limiting.
- Maximum 30 requests per minute per API key within a single process.
- Exponential backoff with jitter.
- HTTP 429 Retry-After handling.
- Network failure retries.
- Paginated NDR event retrieval.
- Stable idempotency headers during write retries.
- Shipment retrieval and write-back API methods.

## 5. Database Model

```mermaid
erDiagram
    SHIPMENTS ||--o{ NDR_EVENTS : contains
    SHIPMENTS ||--o{ CONVERSATIONS : has
    NDR_EVENTS ||--o{ CONVERSATIONS : initiates
    CONVERSATIONS ||--o{ MESSAGES : contains
    CONVERSATIONS ||--o{ TMS_ACTIONS : generates
    SHIPMENTS ||--o{ AUDIT_LOGS : records
```

### Tables

- shipments: Tenant-scoped shipment records.
- ndr_events: Failed delivery events.
- conversations: Conversation state and outcomes.
- messages: Customer and agent messages.
- tms_actions: Write-back payloads and idempotency keys.
- audit_logs: Masked operational activity.

## 6. Planned Conversation Workflow

1. Retrieve an open NDR event.
2. Identify the failure reason.
3. Determine the customer language.
4. Start a reason-specific conversation.
5. Collect and validate customer preferences.
6. Obtain customer confirmation.
7. Persist a pending action and idempotency key.
8. Execute the TMS write-back.
9. Record the result and update the conversation state.
10. Display the shipment timeline and operational metrics.

## 7. Security Design

Implemented foundations:

- Environment-based secret management.
- Masked configuration secrets.
- Disabled SQL parameter logging.
- Database Row Level Security.
- Revoked anonymous and authenticated Data API table access.
- Unique idempotency constraints.

Planned safeguards:

- PII masking before LLM calls and application logging.
- Customer opt-out handling.
- Backend authentication and tenant isolation.
- Restricted agent actions.
- Human takeover.
- Input validation and prompt injection resistance.

## 8. Design Trade-offs

### Single backend process

An in-memory rate limiter reduces infrastructure complexity. Multiple workers would require a shared rate-limiting mechanism.

### PostgreSQL

Relational constraints and transactions support reliable conversation and action persistence.

### Hybrid AI architecture

A planned LLM layer will understand natural language, while deterministic business rules will control shipment modifications.

### Web chat instead of live WhatsApp

A WhatsApp-style simulator is planned to simplify evaluation without requiring external messaging approval.

### Schema initialization

SQLAlchemy create_all is used for the initial prototype. Versioned database migrations are a future improvement.

## 9. Implementation Status – 24 December 2026

Completed:

- Backend foundation.
- TMS client implementation.
- Live authentication and shipment retrieval.
- Full pagination of 2,000 NDR events.
- PostgreSQL connectivity.
- Six database tables.
- Fourteen passing automated tests.

Pending:

- AI conversation agent.
- Persistent action recovery.
- Live TMS write-back verification.
- Evaluation endpoints.
- Frontend and operations dashboard.
- Deployment and end-to-end testing.