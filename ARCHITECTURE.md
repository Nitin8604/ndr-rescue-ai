
# NDR Rescue AI - System Architecture

## 1. Overview

NDR Rescue AI is a multilingual delivery recovery prototype that integrates customer communication, deterministic business rules, persistent conversation tracking and reliable Dellivery TMS write-back.

## 2. High-Level Architecture

```mermaid
flowchart TD
    subgraph Vercel
        A[React Customer Chat]
        B[Operations Dashboard]
    end

    subgraph Render
        C[FastAPI API Layer]
        D[Conversation Service]
        E[Safety and PII Masking]
        F[Multilingual Intent Detection]
        G[Gemini Client]
        H[State Machine]
        I[Action Service]
        J[TMS Client]
        K[Reminder Scheduler]
        L[Recovery Service]
    end

    A <--> C
    B <--> C
    C --> D
    D --> E
    E --> F
    F --> G
    F --> H
    G --> H
    H --> I
    I --> J
    K --> M[(Supabase PostgreSQL)]
    L --> I
    D <--> M
    I <--> M
    J <--> N[Dellivery TMS Sandbox]
```

## 3. Conversation Workflow

```mermaid
sequenceDiagram
    participant U as Customer
    participant B as Backend
    participant A as AI Agent
    participant D as Database
    participant T as TMS

    U->>B: AWB and sandbox key
    B->>T: Fetch shipment and NDR
    B->>D: Create conversation
    B-->>U: Reason-specific greeting
    U->>B: Tomorrow morning
    B->>A: Safe intent analysis
    A-->>B: Structured delivery preference
    B->>B: Validate date and slot
    B-->>U: Request confirmation
    U->>B: YES
    B->>D: Persist pending action
    B->>T: Idempotent reattempt request
    T-->>B: Action result
    B->>D: Persist outcome
    B-->>U: Confirmed result
```

## 4. Conversation State Machine

```mermaid
stateDiagram-v2
    [*] --> Started
    Started --> CollectingDetails
    Started --> AwaitingConfirmation
    CollectingDetails --> AwaitingConfirmation
    AwaitingConfirmation --> ExecutingAction: YES
    AwaitingConfirmation --> CollectingDetails: NO or change
    ExecutingAction --> Resolved: Successful write
    Started --> Escalated: Human help
    CollectingDetails --> Escalated: Human help
    Started --> Closed: Abuse or closure
    Started --> OptedOut: STOP
    CollectingDetails --> OptedOut: STOP
    AwaitingConfirmation --> OptedOut: STOP
    Resolved --> OptedOut: STOP
```

This diagram shows representative transitions. Uncertain TMS writes are recorded for reconciliation rather than reported as successful.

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

| Table | Responsibility |
|---|---|
| shipments | Tenant-scoped shipment information |
| ndr_events | Failed delivery reasons |
| conversations | State, language, outcomes and timestamps |
| messages | Conversation history |
| tms_actions | Action payloads, status and idempotency keys |
| audit_logs | Masked operational events |

Unique constraints prevent duplicate shipment records and duplicate idempotency keys.

## 6. Backend Components

| Module | Responsibility |
|---|---|
| main.py | FastAPI, CORS and application lifecycle |
| eval_routes.py | Evaluation and customer polling endpoints |
| ops_routes.py | Dashboard, timeline and human takeover |
| conversation_service.py | Conversation orchestration |
| agent.py | Intent analysis and AI integration |
| llm_client.py | Gemini communication |
| multilingual.py | Multilingual intent detection |
| localization.py | Localized customer responses |
| safety.py | PII masking and safety rules |
| validators.py | Delivery date, slot and pincode validation |
| state_machine.py | Deterministic conversation transitions |
| action_service.py | Validated TMS action execution |
| tms_client.py | Reliable TMS API communication |
| rate_limiter.py | Per-key request throttling |
| reminder_service.py | Reminder eligibility |
| reminder_scheduler.py | Background reminder processing |
| recovery_service.py | Uncertain action reconciliation |
| models.py | Database entities |
| database.py | Database connections and sessions |

## 7. Reliability Design

The TMS integration uses:

- Bearer token authentication.
- Automatic pagination.
- Per-key sliding-window rate limiting.
- Exponential backoff and jitter.
- Retry-After handling.
- Stable idempotency keys during retries.
- Persistent action status tracking.
- Reconciliation support for uncertain outcomes.

The agent does not directly execute shipment modifications. The state machine and action service validate customer intent and confirmation before execution.

## 8. Business Rules

- Delivery dates must satisfy the TMS scheduling window.
- Sunday delivery is rejected.
- Delivery slots must be supported by the TMS.
- Corrected addresses require structured fields.
- Pincode serviceability is checked before address updates.
- Prepaid conversion requests do not imply completed payment.
- Refusal can lead to confirmed RTO.
- STOP prevents further automated outreach.
- Human escalation transfers conversation responsibility.

## 9. Security and Privacy

- Secrets are stored in environment variables.
- Database parameter logging is restricted.
- Tenant scope is derived from the sandbox API key.
- Customer polling uses a session-specific token.
- PII masking and input restrictions reduce sensitive LLM exposure.
- Address collection uses a structured form.
- Database Row Level Security restricts direct anonymous access.
- Deterministic rules prevent unsupported shipment actions.

These controls are appropriate for prototype evaluation but do not constitute a complete commercial security audit.

## 10. Deployment

| Component | Platform |
|---|---|
| React frontend | Vercel |
| FastAPI backend | Render |
| PostgreSQL | Supabase |
| AI inference | Google Gemini |
| Source control | GitHub |

Frontend:
https://ndr-rescue-ai-nu.vercel.app/

Backend:
https://ndr-rescue-ai-backend-4k12.onrender.com/

CORS permits the configured frontend origin.

## 11. Design Trade-offs

### Hybrid AI

Deterministic rules handle supported intents and business constraints. Gemini assists with language understanding when appropriate. This reduces the risk of unauthorized or hallucinated actions.

### Single Process

In-memory rate limiting and session credentials simplify prototype deployment. Distributed deployment would require shared session storage, distributed locking and rate limiting.

### PostgreSQL

Relational constraints and transactions support durable conversation and action tracking.

### Web Chat

A WhatsApp-style simulator enables evaluation without requiring live messaging provider approval.

### Polling

Customer updates and dashboard refresh use polling rather than WebSockets to simplify deployment.

### Free Hosting

Render and Vercel provide accessible deployment with minimal infrastructure cost. Backend cold starts and background scheduler availability are limitations.

### Schema Management

SQLAlchemy create_all initializes the prototype database. Versioned migrations are a future improvement.

## 12. Future Improvements

- Distributed session storage and rate limiting.
- Stronger authentication and operator authorization.
- Durable background workers and recovery scheduling.
- Live WhatsApp and voice integration.
- Continuous NDR ingestion and bulk outreach.
- Larger multilingual evaluation dataset.
- Measured cost per successful rescue.
- Comprehensive privacy and security testing.

## 13. Verification Status

- 140 automated backend tests passed.
- Frontend build and lint passed.
- Live sandbox TMS integration tested.
- Four-language rescheduling tested.
- Address correction and human takeover tested.
- Production customer chat and dashboard verified.
- Production operator polling and ambiguous-write recovery need further live verification.

Status: deployed hackathon prototype as of 27 December 2026.
