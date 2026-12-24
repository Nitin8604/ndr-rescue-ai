# Discovery Note – NDR Rescue AI

## 1. Problem Statement

Dellivery experiences an 18% first-attempt failure rate for cash-on-delivery shipments. Its 40-person NDR operations team manually contacts customers using spreadsheets, reaching approximately 35% of affected customers. Each shipment returned to origin costs the brand ₹150–₹200.

The proposed solution automates customer communication and delivery issue resolution using a multilingual AI agent integrated with the Transport Management System (TMS).

## 2. Users and Stakeholders

- Customers: Resolve failed deliveries through chat.
- NDR operations team: Monitor conversations and take over when required.
- Operations head: Monitor rescue rates, resolution time and costs.
- TMS engineering team: Ensure reliable and accurate shipment updates.
- Brands: Reduce return costs and improve delivery success.

## 3. Current Workflow

Failed delivery → NDR generated → Spreadsheet → Manual customer call → Resolution or RTO.

## 4. Proposed Workflow

TMS polling → NDR ingestion → Multilingual AI conversation → Customer confirmation → Validated TMS write-back → Operations dashboard.

## 5. Success Metrics

| Metric | Baseline | Target |
|---|---|---|
| RTO rate | 31% | Below 24% |
| Re-attempt success | Not specified | Above 70% |
| Customer contact time | Not specified | Within 30 minutes |
| Median resolution time | Not specified | Under 2 hours |
| Cost per rescued shipment | Not specified | Aim for ₹10 or less |

These are pilot targets, not measured implementation results.

## 6. In Scope

- Reliable TMS integration with retries, pagination and rate limiting.
- English, Hindi, Hinglish and Tamil conversations.
- Delivery rescheduling, address correction and prepaid conversion.
- Customer-confirmed outcomes and idempotent TMS write-backs.
- Pincode validation and shipment timelines.
- One reminder followed by human escalation.
- Operations dashboard, filters, metrics and human takeover.
- PII masking, opt-out and safe conversation handling.

## 7. Out of Scope

- Real courier route optimization.
- Warehouse and inventory management.
- Processing payments directly.
- Refunds, discounts or free-delivery promises.
- Production WhatsApp Business integration during the pilot.

## 8. Risks and Mitigation

| Risk | Mitigation |
|---|---|
| TMS failures | Bounded retries with exponential backoff |
| Duplicate rescheduling | Persistent idempotency keys |
| API rate limits | Maximum 30 requests per minute per key |
| Missing webhook events | Periodic paginated polling |
| Incorrect AI decisions | Structured outputs and deterministic validation |
| Customer privacy | Mask PII before LLM calls and logging |
| Unresponsive customer | One reminder, then human escalation |
| Invalid delivery dates | Validate date, slot and Sunday restrictions |

## 9. Acceptance Criteria

The pilot must demonstrate end-to-end NDR resolution, verified TMS updates, multilingual conversations, safe customer handling and an accessible operations console. The required automated evaluation endpoints must be available on the deployed application when evaluation mode is enabled.

## 10. NDR Data Analysis

On 24 December 2026, a live TMS pagination test retrieved all 2,000 open NDR events in 65.85 seconds, with 100% record coverage and zero duplicate NDR IDs.

| NDR Reason | Count | Percentage |
|---|---:|---:|
| CUSTOMER_NOT_REACHABLE | 757 | 37.85% |
| ADDRESS_ISSUE | 462 | 23.10% |
| FUTURE_DELIVERY_REQUESTED | 270 | 13.50% |
| CUSTOMER_REFUSED | 266 | 13.30% |
| COD_NOT_READY | 245 | 12.25% |
| **Total** | **2,000** | **100%** |

### Key Findings

Customer unavailability and address issues account for 60.95% of all observed NDR events. Therefore, customer re-engagement, delivery rescheduling and address correction are prioritized in the proposed solution.

The remaining workflows address future delivery requests, customer refusal and COD payment readiness.

Source: Live Dellivery TMS sandbox pagination test. Detailed results are available in `docs/testing.md`.