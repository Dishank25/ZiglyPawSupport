![Zigly PawSupport · FAQ routing for pet care](docs/assets/pawsupport-cover.svg)

# Zigly PawSupport

**A containment-first, multi-layer customer support chatbot (deterministic FAQ routing + guarded LLM rephrasing).**

[Trace an FAQ through the router](backend/rag/l1_router.py) · [Inspect the offline evaluation](evaluation/run_evaluation.py) · [Run it locally](#setup--run)

## Overview

Zigly PawSupport is a pet-care customer-support assistant built **containment-first**: it prefers deterministic FAQ answers from a curated knowledge base, uses semantic retrieval **only** against approved FAQ vectors, and lets an LLM rephrase that approved context into natural language **without inventing facts**. Risky, ambiguous, or out-of-scope requests are refused or escalated rather than guessed. The stack is a **FastAPI** backend with a single static **HTML** frontend.

## Architecture

```
Frontend (index.html, sendMessage)
   │  POST /chat  { message } + session-id header
   ▼
FastAPI /chat (backend/main.py, chat)
   ▼
Orchestration (rag_service.py, answer_with_rag)
   ├─ deterministic pre-checks: greeting / human-support / compensation
   ├─ ambiguity clarification (template menus)
   ▼
L1 FAQ routing (l1_router.py, l1_router)
   exact → semantic → alias  +  capability guard (pre-filter)
   ▼
LLM rephrase of approved context (rag_answer.py, generate_rag_answer)
   ▼
[if no L1 match] capability guard again → L2 transactional flow / L3 refusal
   ▼
Response  { reply }
```

Where each piece lives:

- **API entrypoint** — [`backend/main.py`](backend/main.py) → `chat()` parses the request and delegates to `answer_with_rag()`.
- **Orchestration / session state** — [`backend/rag/rag_service.py`](backend/rag/rag_service.py) → `answer_with_rag()` owns greeting/clarification handling, entity extraction, routing, slot filling, and tone.
- **L1 FAQ routing** — [`backend/rag/l1_router.py`](backend/rag/l1_router.py) → `l1_router()` runs `match_exact` → `match_semantic` → `match_alias`.
- **Semantic retrieval** — [`backend/rag/retrieval.py`](backend/rag/retrieval.py) → `retrieve_relevant_faqs()` scores the query against precomputed FAQ embeddings.
- **Guarded rephrasing** — [`backend/rag/rag_answer.py`](backend/rag/rag_answer.py) → `generate_rag_answer()` rephrases approved context and rejects factual drift.
- **L2 transactional layer** — [`backend/systems/system_router.py`](backend/systems/system_router.py) → `route_system_intent()` maps intents to (mock) system handlers.

**Layering:** **L1** = deterministic FAQ/policy answers · **L2** = transactional flows (order status, returns, refunds, payments, inventory, complaints) behind slot prompts and **mock** system clients · **L3** = human-handoff refusal for unsupported, unsafe, or agent-requested cases.

## Key design decisions

- **Containment-first, LLM-last.** Every turn tries deterministic FAQ matching *before* any generative model. The LLM is only ever used to (a) rephrase already-approved KB text or (b) classify intent as a last-resort fallback — never to author facts. This is the primary defense against hallucination.
- **Three-tier retrieval: exact → semantic → alias.** Exact canonical-question match first, then semantic similarity over approved FAQ vectors, then token-overlap alias matching. **Only the semantic tier filters by capability level and negative keywords**; exact and alias matches do not, which is a deliberate (and documented) tradeoff worth knowing when reasoning about behavior.
- **Capability guard runs in TWO places.** The same `capability_guard()` deterministically blocks unsupported/unsafe phrasing (instant refunds, reverse payments, "cancel all", crypto, etc.) both as an **L1 pre-filter** inside [`l1_router.py`](backend/rag/l1_router.py) *and* again **before the LLM intent fallback** inside [`rag_service.py`](backend/rag/rag_service.py). The double-guard ensures a guard-violating query can never reach the LLM or L2, regardless of which path it takes.
- **Deterministic tone + clarification layers.** Response tone (`_apply_tone`) and ambiguity clarification menus are **template-based dictionary lookups, not LLM calls**, so phrasing for these stays stable and predictable across runs.
- **Every successful L1 answer is LLM-rephrased.** Matched KB answers are passed through `generate_rag_answer()` for a natural tone, with a fact-drift check that falls back to the raw KB text if numbers/IDs change. **Honest tradeoff:** in normal runtime this means one `gpt-4o-mini` call per answered FAQ turn (added cost/latency). In evaluation mode the rephrase is skipped and raw context is returned, so evals are deterministic and offline.

## Evaluation

A core differentiator of this project is a **custom evaluation harness** ([`evaluation/run_evaluation.py`](evaluation/run_evaluation.py)) that runs offline (`EVAL_MODE=true` disables all OpenAI calls) so results are deterministic and reproducible without an API key.

| Suite | What it checks | Result |
|---|---|---|
| `--mode l1` | Correct response **type** (ANSWER / REFUSAL / CLARIFY) across 63 broad FAQ, trap, and clarification cases | **62 / 63 passing** |
| `--mode l1 --strict` | The **exact correct FAQ key** was retrieved (not just a plausible-looking answer) across 53 cases | **53 / 53 passing** |

**Strict mode** is the stronger guarantee: it bypasses the orchestration layer, calls `l1_router()` directly, and asserts the precise `expected_faq_key` — catching cases where the bot returns a confident but *wrong* FAQ that a type-only check would let pass.

**The one known L1 non-failure:** test `support_01` (`"contact customer support"`) expects an FAQ answer, but the bot correctly treats it as a human-support request and escalates to an L3 handoff refusal. The behavior is intended; the **test expectation is stale**, not the code.

## Setup & run

Windows (PowerShell), from the repo root:

```powershell
# 1. Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1

# 2. Install backend dependencies
pip install -r backend/requirements.txt

# 3. Add your OpenAI key (used for embeddings + rephrasing in normal runtime)
#    Create a .env file in the repo root containing:
#    OPENAI_API_KEY=sk-...

# 4. Start the API
uvicorn backend.main:app --reload
```

Then open [`frontend/index.html`](frontend/index.html) in a browser. The frontend calls the API at `http://127.0.0.1:8000/chat`.

## Running evaluations

Evaluations run fully offline — set `EVAL_MODE=true` so no OpenAI calls are made:

```powershell
$env:EVAL_MODE = "true"

# Broad L1 behavior suite (response-type assertions)
python -m evaluation.run_evaluation --mode l1

# Strict L1 suite (exact FAQ-key assertions)
python -m evaluation.run_evaluation --mode l1 --strict
```

The runner also forces `INTENT_MODE=DEMO` so behavior never depends on your local `.env`.

## Project structure

```
.
├── backend/
│   ├── main.py              # FastAPI app + POST /chat endpoint
│   ├── rag/                 # Orchestration + retrieval + answer generation
│   │   ├── rag_service.py   #   answer_with_rag(): central orchestration & session state
│   │   ├── l1_router.py     #   exact/semantic/alias FAQ routing + capability guard
│   │   ├── retrieval.py     #   semantic retrieval over FAQ embeddings
│   │   ├── embeddings.py    #   offline embedding generation script
│   │   ├── rag_answer.py    #   strict context-bound LLM rephrasing + drift check
│   │   └── capability_guard.py  # intent → capability-level lookup
│   ├── intent/              # Last-resort intent detection (LLM + deterministic demo)
│   ├── systems/             # L2 transactional router + MOCK system clients
│   │   ├── system_router.py #   route_system_intent(): intent → handler registry
│   │   └── clients/         #   OMS / WMS / Payments / CRM (mock implementations)
│   ├── kb/                  # Knowledge base JSON (FAQs, aliases, capabilities, slots)
│   ├── data/                # FAQ text + generated embedding cache
│   └── utils/               # Vector math helpers
├── evaluation/              # Custom eval runner + L1/L2 test suites
├── frontend/
│   └── index.html           # Static single-page chat UI
└── docs/                    # Architecture, walkthrough, engineering notes, roadmap
```

## Documentation

Deeper docs live in [`docs/`](docs/):

- [`docs/CODE_WALKTHROUGH.md`](docs/CODE_WALKTHROUGH.md) — file-by-file walkthrough, audited against the code, with the full end-to-end request trace.
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — architecture overview and layer breakdown.
- [`docs/ENGINEERING_NOTES.md`](docs/ENGINEERING_NOTES.md) — completed work, deferred fixes, and rollout notes.
- [`docs/ROADMAP.md`](docs/ROADMAP.md) — phased roadmap and future hardening plans.

## Scope & status

This is a **portfolio / educational project**, not production software. In particular, the **L2 transactional handlers (CRM / OMS / Payments / WMS) are mock implementations** that return deterministic canned responses — real API integration is a future phase. Session state is in-memory only, there is no rate limiting or durable logging, and CORS is open for local development. The focus here is the *design*: containment-first routing, layered guardrails, and a rigorous evaluation harness.

