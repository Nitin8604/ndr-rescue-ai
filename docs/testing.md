# Testing Report – NDR Rescue AI

## Test Date

24 December 2026

## 1. Live TMS Integration Testing

| Test | Result |
|---|---|
| TMS authentication | PASS |
| NDR API connectivity | PASS |
| Shipment details API | PASS |
| Full pagination | PASS |
| Expected records | 2,000 |
| Retrieved records | 2,000 |
| Unique NDR IDs | 2,000 |
| Duplicate records | 0 |
| Data coverage | 100% |
| Execution time | 65.85 seconds |

## 2. NDR Reason Distribution

| Reason | Count | Percentage |
|---|---:|---:|
| CUSTOMER_NOT_REACHABLE | 757 | 37.85% |
| ADDRESS_ISSUE | 462 | 23.10% |
| FUTURE_DELIVERY_REQUESTED | 270 | 13.50% |
| CUSTOMER_REFUSED | 266 | 13.30% |
| COD_NOT_READY | 245 | 12.25% |
| Total | 2,000 | 100% |

## 3. Automated Reliability Tests

| Test | Result |
|---|---|
| Successful request and authentication | PASS |
| HTTP 500 retry | PASS |
| HTTP 429 Retry-After handling | PASS |
| Invalid credentials handling | PASS |
| Network failure retry | PASS |
| Idempotency key reuse | PASS |
| Missing idempotency key rejection | PASS |
| Pagination | PASS |
| Sliding-window rate limiter | PASS |
| Repeated pagination prevention | PASS |

## 4. Database Tests

| Test | Result |
|---|---|
| PostgreSQL connectivity | PASS |
| Required database tables | PASS |
| Unique idempotency constraint | PASS |
| Row Level Security | PASS |

## 5. Test Summary

- Total automated tests: 14
- Passed: 14
- Failed: 0
- Success rate: 100%
- Execution time: 8.12 seconds
- Environment: Windows, Python 3.14.4

## 6. Reproduction Commands

From the backend directory:

```bash
python test_connection.py
python test_pagination.py
python -m pytest test_tms_client.py test_database.py -v
```

Database integration tests require a configured PostgreSQL database with initialized tables.

## 7. Current Limitations

- Live TMS read operations have been verified.
- Failure handling and idempotency header reuse have been tested using simulated HTTP responses.
- Live write-back verification is pending.
- Persistent idempotency recovery is pending.
- Conversation agent and end-to-end evaluation are pending.
- The rate limiter currently operates within a single backend process.
- Database RLS is enabled, but application-level authorization and tenant isolation still require implementation.