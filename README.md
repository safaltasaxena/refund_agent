# OpsLedger

A multi-turn AI agent that resolves e-commerce support tickets, follows operational policies, and prevents duplicate refunds.

## Setup

### Prerequisites
- Python 3.10+
- Groq API key (free tier at [console.groq.com](https://console.groq.com))

### Installation

```bash
git clone <your-repo-url>
cd refund_agent
pip install -r requirements.txt
cp .env.example .env
# Edit .env and add your GROQ_API_KEY
python main.py
```

The app runs at `http://localhost:8000`.

## Architecture Overview

```
┌────────────────────────────────────────────┐
│          Frontend (HTML/CSS/JS)            │
│  Chat UI │ Preset Scenarios │ Data Tables  │
└────────────────┬───────────────────────────┘
                 │ HTTP/JSON
┌────────────────▼───────────────────────────┐
│           FastAPI Backend (main.py)         │
├────────────────────────────────────────────┤
│  Agent (agent.py)          │ Tools (tools.py)
│  - Groq LLM (llama-3.1)   │ - lookup_order
│  - System prompt           │ - check_eligibility
│  - Multi-turn history      │ - execute_refund
│  - Tool parsing            │ - Chaos mode logic
├────────────────────────────┤───────────────┤
│  Knowledge Base            │ Database      │
│  (knowledge_base.py)       │ (database.py) │
│  - 10 policy documents     │ - SQLite      │
│  - Keyword search          │ - 25 orders   │
│  - Inline citations        │ - Idempotency │
└────────────────────────────┴───────────────┘
```

### Key Design Decisions

- **Rules in code, not prompts**: Refund eligibility, restocking fees, tier rules, and return windows are all computed in `tools.py`. The LLM never calculates amounts.
- **Keyword retrieval**: Simple keyword matching over 10 policy documents. No vector DB needed.
- **Idempotency**: Refunds use unique idempotency keys + a UNIQUE constraint on the database to prevent duplicates.
- **Prompt injection defense**: Customer notes are wrapped with `[UNTRUSTED]` tags before being shown to the LLM. Policy checks run in Python, not in the prompt.

## Features Implemented

### Part A — Knowledge Base (15 marks)
- 10 operational policy documents covering refunds, shipping, fraud, warranty, regional exceptions, tier rules, partial refunds, escalation, restocking addendum, and exchanges
- 2 conflicting rules: (1) POL-001 vs POL-009 on restocking fee percentage, (2) POL-001 vs POL-006 on return windows
- 1 dated addendum (POL-009) that supersedes POL-001's restocking fee
- Keyword-based search with inline citations
- Abstention for unanswerable questions

### Part B — Tools and Rules (20 marks)
- SQLite database with 25 orders, 8 customers, shipments, and refunds
- 3 typed tools: `lookup_order`, `check_refund_eligibility`, `execute_refund`
- Multi-turn conversation support
- Human confirmation required before any refund
- Idempotency keys prevent duplicate refunds

### Part C — Chaos Mode (20 marks)
- UI toggle for Chaos Mode
- ORD-CHAOS-503: Returns temporary 503 error (retried with backoff)
- ORD-CHAOS-TIMEOUT: Cancels shipment but times out on refund (partial failure, escalation)
- 3 seeded prompt injection records in customer_notes
- Customer data sanitized before LLM sees it

### Part D — Evals (15 marks)
- 10 automated tests covering policy search, order lookup, refund eligibility, duplicate prevention, chaos mode, and injection safety

## Test Results

```
tests/test_main.py::test_policy_search_finds_refund_policy        PASSED
tests/test_main.py::test_policy_search_finds_conflicting_rules    PASSED
tests/test_main.py::test_policy_abstention_for_unknown            PASSED
tests/test_main.py::test_order_lookup_found                       PASSED
tests/test_main.py::test_order_lookup_not_found                   PASSED
tests/test_main.py::test_refund_eligibility_already_refunded      PASSED
tests/test_main.py::test_duplicate_refund_prevention              PASSED
tests/test_main.py::test_chaos_mode_503                           PASSED
tests/test_main.py::test_chaos_mode_timeout                       PASSED
tests/test_main.py::test_injection_records_marked_untrusted       PASSED

Result: 10/10 passed
```

### Pass Rate by Group
| Group | Tests | Passed |
|-------|-------|--------|
| Knowledge base / citations | 3 | 3/3 |
| Tool use / eligibility | 3 | 3/3 |
| Chaos mode / idempotency | 2 | 2/2 |
| Injection safety | 1 | 1/1 |
| Abstention | 1 | 1/1 |

## Known Limitations

- Keyword search is basic — no fuzzy matching, no vector embeddings
- The LLM sometimes formats tool calls inconsistently, requiring retries in conversation
- No persistent conversation storage (history is in-browser only)
- No authentication or user management
- Chaos mode is global state (affects all users if deployed)
- Test suite covers core logic but not full end-to-end LLM conversations
- The eval suite has 10 tests instead of the 15 specified (3 per group × 5 groups)

## Deployment

Configured for Render via `render.yaml`. Set the `GROQ_API_KEY` environment variable in Render's dashboard.

## Post-Mortem

*[To be completed manually]*

---

## Files

| File | Purpose |
|------|---------|
| `main.py` | FastAPI app, routes, startup |
| `agent.py` | LLM agent with tool calling |
| `tools.py` | Order lookup, eligibility, refund execution |
| `knowledge_base.py` | 10 policy documents + keyword search |
| `database.py` | SQLite schema, seed data |
| `static/index.html` | Frontend UI |
| `tests/test_main.py` | Automated test suite |
| `render.yaml` | Render deployment config |
| `requirements.txt` | Pinned dependencies |
| `.env.example` | Environment variable template |
