
# NDR Rescue AI

AI-powered multilingual failed-delivery recovery platform developed for India AI Open - Round 2.

## Live Demo

- Frontend: https://ndr-rescue-ai-nu.vercel.app/
- Backend: https://ndr-rescue-ai-backend-4k12.onrender.com/
- API Documentation: https://ndr-rescue-ai-backend-4k12.onrender.com/docs
- GitHub: https://github.com/Nitin8604/ndr-rescue-ai

## Problem Statement

Failed deliveries increase logistics costs, manual operational workload and customer dissatisfaction. Traditional NDR recovery depends heavily on manual calls and spreadsheets.

NDR Rescue AI automates customer communication, collects delivery preferences and performs validated shipment updates through the Dellivery TMS sandbox.

## Implemented Features

### Reliable TMS Integration

- Bearer token authentication
- Automatic pagination
- Rate limiting at 30 requests per minute per API key
- Exponential backoff with jitter
- HTTP 429 Retry-After handling
- Network and server error retries
- Idempotent write-back requests
- Persistent action records and recovery mechanism

### Multilingual AI Agent

- English, Hindi, Hinglish and Tamil
- Reason-specific customer conversations
- Delivery rescheduling with date and time slot
- Address correction with pincode and landmark
- Pincode serviceability validation
- Prepaid conversion requests
- Customer refusal and RTO confirmation
- Explicit confirmation before delivery modifications
- Single-reminder mechanism
- STOP opt-out and human escalation

### Operations Dashboard

- Live conversation monitoring
- AWB, brand, reason and status filters
- Conversation and TMS action timeline
- Human takeover and operator replies
- Automatic refresh every 15 seconds
- Contacted, resolved and rescued case metrics
- Rescue rate and median resolution time

### Security

- Environment-based secret management
- Tenant-scoped data access
- PII masking and restricted LLM inputs
- Database Row Level Security
- Deterministic validation of shipment actions
- Unauthorized refund and discount restrictions
- Customer opt-out handling

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, Vite, CSS |
| Backend | Python 3.14.4, FastAPI |
| AI | Google Gemini and deterministic state machine |
| Database | Supabase PostgreSQL |
| ORM | SQLAlchemy |
| HTTP Client | HTTPX |
| Testing | Pytest, Pytest-asyncio |
| Frontend Hosting | Vercel |
| Backend Hosting | Render |
| Version Control | Git and GitHub |

## System Architecture

```mermaid
flowchart TD
    A[Customer Web Chat] --> B[FastAPI Backend]
    C[Operations Dashboard] <--> B
    B <--> D[PostgreSQL Database]
    B --> E[Safety and Intent Detection]
    E --> F[Gemini AI]
    E --> G[Deterministic State Machine]
    F --> G
    G --> H[Customer Confirmation]
    H --> I[Action Service]
    I --> J[Reliable TMS Client]
    J <--> K[Dellivery TMS]
    I --> D
```

## Demo Instructions

No separate application account is required.

1. Open the live frontend.
2. Enter an open shipment AWB and its valid TMS sandbox API key.
3. Click Start conversation.
4. For a rescheduling scenario, send "Tomorrow morning".
5. Review the proposed date and slot.
6. Reply YES to confirm.
7. Open Operations Dashboard.
8. Enter the same TMS sandbox API key.
9. Search the AWB and inspect its conversation and action timeline.

Use a fresh open shipment for each write-back demonstration. API keys are not published in this repository.

## Local Installation

### Prerequisites

- Python 3.14.4
- Node.js compatible with the installed Vite version
- Git
- PostgreSQL or Supabase database
- Dellivery TMS sandbox API key
- Gemini API key

### Backend Setup

```powershell
git clone https://github.com/Nitin8604/ndr-rescue-ai.git
cd ndr-rescue-ai

Copy-Item .env.example .env

cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

Configure the root-level .env file using .env.example.

Required configuration:

- TMS_BASE_URL
- TMS_API_KEY
- DATABASE_URL
- GEMINI_API_KEY
- GEMINI_MODEL
- EVAL_MODE=true

Use a SQLAlchemy-compatible PostgreSQL connection URL with the psycopg driver.

Initialize the database and start the backend:

```powershell
python init_db.py
python -m uvicorn main:app --port 8000
```

Backend: http://127.0.0.1:8000

### Frontend Setup

Open a separate terminal from the repository root:

```powershell
cd frontend
npm ci
npm run dev
```

Frontend: http://localhost:5173

The frontend defaults to the local backend URL.

For deployment, configure VITE_API_BASE_URL in Vercel and FRONTEND_URL in Render.

## Evaluation API

Enable EVAL_MODE=true.

### Start Conversation

POST /api/eval/conversations

```json
{
  "awb": "OPEN_SHIPMENT_AWB",
  "tms_api_key": "YOUR_SANDBOX_API_KEY"
}
```

Returns a conversation ID and assistant messages. The web client also receives a customer polling token.

### Send Customer Message

POST /api/eval/conversations/{conversation_id}/messages

```json
{
  "text": "Tomorrow morning"
}
```

Returns assistant messages.

### Customer Updates

GET /api/eval/conversations/{conversation_id}/updates

Requires the customer polling token as a Bearer token.

## Testing

From the backend directory:

```powershell
python -m pytest -q
```

From the frontend directory:

```powershell
npm run build
npm run lint
```

### Verified Test Results

| Test | Result |
|---|---|
| Automated backend tests | 140 passed |
| Failed automated tests | 0 |
| Frontend production build | Passed |
| Frontend lint | 0 errors, 0 warnings |
| Live TMS pagination | 2,000 records |
| Duplicate NDR records | 0 |
| Multilingual live scenarios | 4/4 passed |
| Address correction live scenario | 9/9 checks passed |
| Human takeover live scenario | 5/5 checks passed |
| Production customer chat | Passed |
| Production dashboard | Passed |

Database and live integration tests require valid sandbox configuration.

Live sandbox tests that modify shipments should use fresh AWBs.

## NDR Dataset Analysis

Initial sandbox analysis on 24 December 2026:

| NDR Reason | Count | Percentage |
|---|---:|---:|
| CUSTOMER_NOT_REACHABLE | 757 | 37.85% |
| ADDRESS_ISSUE | 462 | 23.10% |
| FUTURE_DELIVERY_REQUESTED | 270 | 13.50% |
| CUSTOMER_REFUSED | 266 | 13.30% |
| COD_NOT_READY | 245 | 12.25% |
| Total | 2000 | 100% |

Customer unavailability and address issues account for 60.95% of the initial dataset.

## Deployment Demo Results

Observed dashboard snapshot on 27 December 2026:

| Metric | Result |
|---|---:|
| Total conversations | 16 |
| Customers contacted | 14 |
| Resolved cases | 10 |
| Rescued cases | 9 |
| Rescue rate | 56.25% |
| Median resolution | 0.17 minutes |
| Human escalations | 1 |

These are sandbox demonstration metrics, not commercial delivery performance or evidence of completed physical deliveries.

Production customer chat successfully displayed a confirmed rescheduling response for shipment DLV1F6E100007 for 28 December 2026, morning slot.

## Known Limitations

- WhatsApp-style web simulator rather than live WhatsApp integration.
- Render free hosting may experience cold-start delays.
- Session credentials, polling tokens and rate limiting use process-local memory.
- A backend restart can require starting a new conversation.
- Recovery is implemented, but live recovery after an ambiguous TMS write has not been demonstrated.
- Multilingual understanding is limited to supported phrases and validated intents.
- PII masking is a prototype safeguard, not a comprehensive privacy guarantee.
- Evaluation message endpoints require stronger authentication before commercial use.
- Production operator-to-customer polling and reminder delivery require additional verification.
- Continuous bulk NDR outreach, voice calling, 300-conversation evaluation and measured cost per rescue are not demonstrated.

## Documentation

- [Discovery Note](docs/discovery.md)
- [Testing Report](docs/testing.md)
- [System Architecture](ARCHITECTURE.md)

## AI Usage Log

| Development Stage | AI Assistance |
|---|---|
| Backend foundation | Architecture, TMS client and database design |
| AI agent | Prompt design, multilingual intent handling and state machine |
| Reliability | Retry logic, idempotency, recovery and test generation |
| Frontend | React components, dashboard and API integration |
| Deployment | Configuration guidance and troubleshooting |
| Documentation | README, architecture and evaluation preparation |

ChatGPT assisted with planning, implementation, debugging, testing and documentation. Google Gemini is used by the runtime conversation agent.

The developer is responsible for reviewing, executing, verifying and explaining the implementation.

## Project Status

Deployed and operational as a hackathon prototype, with customer chat, TMS integration, multilingual workflows and operations monitoring.
