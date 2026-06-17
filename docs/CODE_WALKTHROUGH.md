# Code Walkthrough

## Scope

This walkthrough explains the project files that make up the Zigly PawSupport chatbot. It covers backend code, frontend code, knowledge base JSON, evaluation fixtures, and existing docs.

Files intentionally not read or documented as project logic:

1. `.env` and `.env.*`: skipped because they can contain secrets.
2. `.git/`: repository metadata, not application logic.
3. `.venv/`, `venv/`, caches, `node_modules/`, `dist/`, and `build/`: dependency or generated runtime folders, not project source.
4. Binary files: none were found in the project source scan.

Special handling:

`backend/data/faq_embeddings.json` is a generated 16 MB JSON cache with 579,794 lines of numeric embedding values. I parsed its full structure and distribution rather than copying every float into this document. Every repeated line in that file is either JSON punctuation, an FAQ key/text field, or one numeric coordinate inside a 1536-dimensional embedding vector.

## Project Summary

This is a customer-support chatbot for Zigly. The system is intentionally containment-first:

1. Prefer deterministic FAQ answers from the knowledge base.
2. Use semantic retrieval only against approved FAQ vectors.
3. Rephrase approved context with an LLM, but prevent factual drift.
4. Use L2 transactional flows only when enabled and only through explicit slot prompts.
5. Refuse unsupported, risky, ambiguous, or human-support cases safely.

The current architecture is a static HTML frontend plus a FastAPI backend. The backend has:

1. An API entrypoint in `backend/main.py`.
2. A central orchestration layer in `backend/rag/rag_service.py`.
3. L1 FAQ routing in `backend/rag/l1_router.py`.
4. Embedding retrieval in `backend/rag/retrieval.py`.
5. LLM rephrasing in `backend/rag/rag_answer.py`.
6. Intent detection fallback in `backend/intent/`.
7. Mock system adapters in `backend/systems/`.
8. JSON knowledge base files in `backend/kb/`.
9. Evaluation suites in `evaluation/`.

## File Coverage

| File | Lines | Purpose |
|---|---:|---|
| `.gitignore` | 17 | Defines secrets, dependency, cache, and generated embedding ignores. |
| `backend/__init__.py` | 0 | Marks `backend` as a Python package. |
| `backend/main.py` | 53 | FastAPI app and `/chat` endpoint. |
| `backend/requirements.txt` | 4 | Python dependencies. |
| `backend/utils/__init__.py` | 1 | Marks shared utility package. |
| `backend/utils/vector_math.py` | 14 | Vector normalization and cosine similarity. |
| `backend/intent/demo_intent.py` | 21 | Keyword/rule intent classifier. |
| `backend/intent/intent_router.py` | 83 | Normalizes intent detection and chooses LLM or demo mode. |
| `backend/intent/llm_intent.py` | 34 | OpenAI intent classification prompt. |
| `backend/rag/__init__.py` | 0 | Marks RAG package. |
| `backend/rag/capability_guard.py` | 21 | Loads capability levels for internal intents. |
| `backend/rag/chunking.py` | 28 | Splits raw FAQ text into chunks. |
| `backend/rag/embeddings.py` | 98 | Generates FAQ embeddings. |
| `backend/rag/l1_router.py` | 330 | Deterministic FAQ router and guardrails. |
| `backend/rag/rag_answer.py` | 108 | Strict context-bound LLM rephrasing. |
| `backend/rag/rag_service.py` | 635 | Main chat orchestration and session flow. |
| `backend/rag/retrieval.py` | 105 | Embedding loading, query embedding, semantic retrieval. |
| `backend/rag/test_chunking.py` | 9 | Small manual chunking script. |
| `backend/systems/system_router.py` | 119 | Maps L2 intents to system handlers. |
| `backend/systems/clients/__init__.py` | 1 | Marks system client package. |
| `backend/systems/clients/oms_client.py` | 67 | Mock order management adapter. |
| `backend/systems/clients/wms_client.py` | 22 | Mock warehouse/inventory adapter. |
| `backend/systems/clients/payments_client.py` | 23 | Mock payments adapter. |
| `backend/systems/clients/crm_client.py` | 24 | Mock complaint/ticket adapter. |
| `backend/kb/canonical_faqs.json` | 86 | 21 canonical FAQ questions and approved answers. |
| `backend/kb/faq_aliases.json` | 598 | 21 FAQ keys with 498 alias phrases. |
| `backend/kb/faq_capabilities.json` | 27 | Capability level mapping: L1, L1_OR_L2, L2, L3. |
| `backend/kb/intent_slots.json` | 42 | Required slots, prompts, and handlers for L2 intents. |
| `backend/kb/slot_validations.json` | 14 | Slot validation rules. |
| `backend/data/faqs_customer.txt` | 21 | Plain list of customer FAQ questions. |
| `backend/data/faq_embeddings.json` | 579,794 | Generated embedding cache. |
| `evaluation/__init__.py` | 0 | Marks evaluation package. |
| `evaluation/run_evaluation.py` | 238 | CLI runner for L1/L2 evaluation suites. |
| `evaluation/test_cases_v1.json` | 70 | L1 broad behavior test suite, 63 tests. |
| `evaluation/test_cases_v1_strict.json` | 61 | Strict L1 FAQ-key suite, 53 tests. |
| `evaluation/test_cases_v2.json` | 140 | Pure L2 slot prompting suite, 17 tests. |
| `evaluation/test_cases_v2_hybrid.json` | 252 | Hybrid L1/L2 source suite, 35 tests. |
| `frontend/index.html` | 198 | Static chatbot UI. |
| `docs/ARCHITECTURE.md` | 161 | Existing architecture overview. |
| `docs/ENGINEERING_NOTES.md` | 181 | Existing completed/deferred work notes. |
| `docs/EXECUTION_CHECKLIST.md` | 149 | Existing execution log and daily checklist. |
| `docs/ROADMAP.md` | 611 | Existing phased roadmap. |

## Architecture

### Components

The system has five main runtime components.

1. Frontend UI:
   `frontend/index.html` renders a chat panel, collects user input, generates a browser session ID, and calls the backend.

2. API layer:
   `backend/main.py` exposes `POST /chat`. It accepts a JSON body and optional `session-id` header.

3. Orchestration layer:
   `backend/rag/rag_service.py` owns conversation state, greeting handling, ambiguity clarification, L1/L2 routing, slot filling, and response formatting.

4. Retrieval and answer layer:
   `backend/rag/l1_router.py`, `backend/rag/retrieval.py`, `backend/rag/embeddings.py`, and `backend/rag/rag_answer.py` find FAQ answers and rephrase approved context.

5. L2 system layer:
   `backend/systems/system_router.py` and `backend/systems/clients/*` map transactional intents to mock adapters.

### Capability Levels

The knowledge base uses these capability labels:

1. `L1`: answerable as FAQ/policy information.
2. `L1_OR_L2`: can answer as FAQ first, then optionally proceed to system lookup if L2 is enabled.
3. `L2`: transactional, requires slots and a system handler.
4. `L3`: needs human support or must be refused by the bot.

> **Verification note (capability ≠ L1 gate):** Capability is consulted *after* L1 already matched, only to decide whether to (a) append the L2 CTA (`L2`/`L1_OR_L2`) or (b) return a plain L1 answer. It is **not** used to refuse an L1 match. `l1_router()` filters by capability **only inside `match_semantic()`** (semantic candidates must be `L1`); `match_exact()` and `match_alias()` do **not** check capability. Consequently a canonical FAQ whose capability is `L3` (e.g. `cancel_after_ship`) is still answered as a normal L1 `ANSWER` when it matches exactly or by alias — see the corrected L3 Flow section below. The `L3` refusal path only fires on the LLM-intent fallback (`determine_capability()` in `capability_guard.py`).

Current counts in `faq_capabilities.json`:

1. `L1`: 16 keys.
2. `L1_OR_L2`: 1 key.
3. `L2`: 7 keys.
4. `L3`: 1 key.

## Runtime Data Flow

### Normal UI Request

1. User types a message in `frontend/index.html`.
2. Frontend sends:

```http
POST http://127.0.0.1:8000/chat
Content-Type: application/json
session-id: <browser-generated-id>
```

Body:

```json
{ "message": "user text" }
```

3. `backend/main.py` parses the body into `ChatRequest`.
4. `backend/main.py` passes `message`, `session_id`, and optional `user_name` into `answer_with_rag()`.
5. `answer_with_rag()` creates or loads in-memory session state from `_SESSIONS`.
6. It handles follow-up yes/no, greetings, human-support requests, compensation requests, clarification replies, and freeform clarification state before retrieval.
7. It extracts entities:
   - `order_id`: first numeric token with 4 or more digits.
   - `transaction_id`: alphanumeric value after transaction/payment/reference wording.
   - `product_name`: quoted text or a `product/item name:` pattern.
8. It may trigger deterministic clarification for short ambiguous words like `order`, `payment`, `refund`, `return`, `delivery`, or `complaint`.
9. If L1 is allowed, it calls `l1_router(query)`.
10. `l1_router()` normalizes text, applies guardrails, then tries exact match, semantic match, and alias match.
11. If L1 matches, `generate_rag_answer()` rephrases the approved answer unless `EVAL_MODE=true`.
12. If matched FAQ can bridge to L2 and `L2_ENABLED=true`, the bot appends a CTA asking the user to say yes.
13. If L2 is active, the service collects required slots, validates them, calls `route_system_intent()`, rephrases the system response, and asks whether the user needs more help.
14. If L1 fails and L2 is disabled, the bot refuses safely.
15. If L1 fails and L2 is enabled, it applies capability guardrails, then uses intent detection as a last resort.
16. `backend/main.py` extracts `response["message"]` and returns `{"reply": message}` to the frontend.

### L1 Flow

L1 is the FAQ path.

1. Input is normalized by lowercasing, removing punctuation, compacting whitespace, and applying a small lemmatization dictionary.
2. Guardrails reject:
   - multi-intent queries using `and`, `&`, or comma,
   - conditional edge cases like opened/damaged/broken/45/forty/fifty,
   - out-of-scope terms like sell/buy/price/cost/weather,
   - noise with length <= 2 or no alphabetic characters,
   - capability violations such as same-day delivery, crypto, cancel all, force refund, or missing order ID.
3. The match order is **exact → semantic → alias** (`match_exact` at l1_router.py:374, `match_semantic` at :379, `match_alias` at :384). The router-level docstring and inline comments match the code.
4. Exact match compares the normalized query to each canonical FAQ question (score `1.0`, source `exact`).
5. Semantic match embeds the query and compares it to precomputed vectors in `faq_embeddings.json`. It is called with `threshold=0.75, top_k=5`. **Only semantic candidates are filtered to capability `L1`** and by negative keywords; exact and alias matches are **not** capability-filtered.
6. Alias match uses token-overlap ratio (`overlap / max(len)`) against normalized alias phrases, requiring ratio `>= 0.65` (score `0.95`, source `alias`).
7. The returned match includes `faq_key`, `answer`, `score`, and `source`.

> **Note (cost/latency):** Every successful L1 match is unconditionally passed through `generate_rag_answer()` (rag_service.py:491) *before* any branching. In normal runtime (`EVAL_MODE` unset) this is a live `gpt-4o-mini` call on **every answered FAQ turn** — i.e. the deterministic KB answer is always re-written by the LLM (then fact-drift-checked). In `EVAL_MODE=true` the rephrase is skipped and the raw context is returned, so evals never hit the API. The `match_semantic` *docstring* claims threshold `0.82`, but the actual call passes `0.75` — trust the code.

### L2 Flow

L2 is the transactional path.

1. L2 is gated by `L2_ENABLED=true` or `EVAL_PURE_L2=true`.
2. A matched L1 FAQ with capability `L2` or `L1_OR_L2` can set `awaiting_intent`.
3. If the next user turn says yes or provides a slot, the service sets `pending_intent`.
4. `intent_slots.json` defines required slots and the prompt for each L2 intent.
5. `_validate_slot()` checks values using `slot_validations.json`.
6. Once all slots are present, `route_system_intent()` finds a handler in the explicit `HANDLERS` registry.
7. The handler calls a mock client, such as OMS, WMS, Payments, or CRM.
8. The service wraps the response as `SYSTEM_RESPONSE` and appends follow-up text.

### L3 Flow

L3 is the refusal/escalation path.

The bot refuses or routes to support for:

1. Direct requests for a human, agent, representative, or support agent (`_is_support_request()` → `REFUSAL`/`L3`, checked at the very top of `answer_with_rag()`, before any routing).
2. Compensation requests for late delivery (`_is_compensation_request()` → `REFUSAL`/`L3`).
3. Unsupported policy overrides like instant refunds, reverse payment, or crypto — caught deterministically by `capability_guard()` (in `l1_router.py`), which runs both as an L1 pre-filter *and* again before the LLM intent fallback.
4. Intents whose capability is `L3` **only on the LLM-intent fallback path** — i.e. when L1 found no FAQ, L2 is enabled, and `detect_intent()` returns an intent that `determine_capability()` maps to `L3`. 

> **Correction (`cancel_after_ship`):** `cancel_after_ship` is a **canonical FAQ with aliases** and capability `L3`. Because `match_exact()`/`match_alias()` ignore capability, a query like `"cancel after shipping"` is answered as a normal L1 `ANSWER` (the policy text), **not** refused — this is exactly what `test_cases_v1.json` (`cancel_after_ship_01/02`) asserts (`expected_L1: ANSWER`). The `L3` capability for this key only matters if L1 misses and the flow reaches the intent-fallback branch. So `cancel_after_ship` is *not* a reliable example of an L3 refusal.

5. Out-of-scope or unsafe last-resort intent results (`detect_intent()` returns `OUT_OF_SCOPE`/non-`PASS`, or intent has no slot config).

## Runtime Switches

The system behavior depends on environment variables.

| Variable | Default | Effect |
|---|---|---|
| `OPENAI_API_KEY` | none | Required for OpenAI embedding and chat completion calls outside eval/fallback paths. |
| `INTENT_MODE` | `LLM` | `LLM` uses OpenAI intent detection; any other value uses demo rules. |
| `EVAL_MODE` | false | When true, disables LLM answer rephrasing and query embedding calls. |
| `L2_ENABLED` | false | Enables CTA bridge and transactional L2 flows in normal runtime. |
| `EVAL_PURE_L2` | false | Evaluation-only mode that bypasses L1 and forces L2 on. |
| `USE_MOCKS` | true | System clients return mock responses instead of real API calls. |
| `DEFAULT_USER_NAME` | `Dishank` | Used in greeting when request has no `user_name`. |

Client timeout/retry variables also exist:

1. `OMS_TIMEOUT_S`, `OMS_RETRY_MAX`, `OMS_RETRY_BACKOFF_S`.
2. `WMS_TIMEOUT_S`, `WMS_RETRY_MAX`, `WMS_RETRY_BACKOFF_S`.
3. `PAYMENTS_TIMEOUT_S`, `PAYMENTS_RETRY_MAX`, `PAYMENTS_RETRY_BACKOFF_S`.
4. `CRM_TIMEOUT_S`, `CRM_RETRY_MAX`, `CRM_RETRY_BACKOFF_S`.

These are currently included in mock client error messages but real retry logic is not implemented yet.

## Prompt Inventory

### `backend/intent/llm_intent.py`

This file creates a system prompt that tells the model:

1. It is an intent classification engine.
2. It must classify into exactly one intent from a fixed list:
   - `FAQ`
   - `ORDER_STATUS`
   - `ORDER_CANCELLATION`
   - `CANCEL_AFTER_SHIP`
   - `RETURN_REQUEST`
   - `REFUND_STATUS`
   - `PAYMENT_STATUS`
   - `DELIVERY_TIME`
   - `INVENTORY_CHECK`
   - `COMPLAINT`
   - `OUT_OF_SCOPE`
3. It must respond with only the intent name.

The user message is passed as a normal user prompt. The model is `gpt-4o-mini`.

### `backend/rag/rag_answer.py`

This file creates the answer rephrasing prompt. Its logic is stricter than a normal chatbot prompt:

1. If `EVAL_MODE=true`, return context directly.
2. If context is empty, return a fixed refusal without calling the LLM.
3. If context exists, the LLM may only rephrase the approved context.
4. The LLM must not add facts, assumptions, examples, reasoning, steps, policies, numbers, timelines, or disclaimers.
5. The LLM must not mention internal words like context/system/instructions.
6. After the model responds, `_has_fact_drift()` compares numbers and alphanumeric ID tokens in context vs output.
7. If numbers/IDs drift or the model says sorry, the function falls back to the original context.

The model is `gpt-4o-mini`, temperature is `0.0`, and max tokens is `200`.

### Deterministic Prompts And Messages

The project also has many non-LLM prompt templates:

1. Clarification menu prompts in `rag_service.py`, such as `Could you please clarify what you mean by "order"?`.
2. Slot prompts in `intent_slots.json`, such as `Please share your order ID to check the order status.`
3. Tone wrappers in `_apply_tone()`, such as prefixing slot prompts with `Sure,`.
4. L2 system response wrapper: `Here is the update:\n...`.
5. Safe refusal template explaining the bot can answer orders, returns, payments, and delivery.
6. L3 support fallback: `I'm sorry, this needs human support. Please contact support.`
7. Frontend welcome: `Hi - I'm your assistant. Ask me anything!`
8. Frontend network error: `Sorry - there was an error connecting to the server.`

## File-By-File Walkthrough

### `.gitignore`

This file defines files not meant to be committed.

Line-by-line meaning:

1. The first section labels secrets and environment files.
2. `.env`, `.env.*`, and `*.env` keep secrets out of version control.
3. The second section labels Python virtual environments.
4. `.venv/` and `venv/` ignore local dependency installs.
5. The third section labels Python bytecode caches.
6. `__pycache__/`, `*.pyc`, `*.pyc.*`, `*.pyo`, and `*.pyd` ignore generated Python artifacts.
7. The old `analysis/` folder is ignored.
8. `backend/data/faq_embeddings.json` is ignored because it is a large precomputed embedding artifact that can be regenerated.

### `backend/__init__.py`

Empty file. Its purpose is package discovery: Python can import modules under `backend`.

### `backend/main.py`

This is the FastAPI entrypoint.

Important line groups:

1. It imports `load_dotenv()` and immediately calls it so local environment variables are loaded before OpenAI/client code runs.
2. It imports FastAPI, CORS middleware, and Pydantic.
3. It imports `answer_with_rag`, which is the main backend orchestration function.
4. It creates `app = FastAPI()` and a logger named `chatbot.api`.
5. It adds CORS middleware with all origins, methods, and headers allowed.
6. `TrustedHostMiddleware` is imported but not active; related lines are commented.
7. `ChatRequest` defines the accepted request body:
   - `message`: required user text.
   - `user_name`: optional personalization field.
8. `ChatResponse` defines the response body:
   - `reply`: final text returned to the frontend.
9. `@app.post("/chat", response_model=ChatResponse)` registers the only backend HTTP endpoint.
10. The endpoint reads optional `session-id` from an HTTP header.
11. It copies `request.message` into `user_query`.
12. It calls `answer_with_rag(user_query, session_id=session_id, user_name=request.user_name)`.
13. Any uncaught exception is logged with stack trace and returns a safe internal-error reply.
14. If `answer_with_rag()` returns a dict, it extracts `message`.
15. If it returns a string, it treats that string as a legacy response.
16. Any other return type becomes a generic error reply.
17. It returns `{"reply": message}` to match `ChatResponse`.

### `backend/requirements.txt`

Four runtime packages are listed:

1. `fastapi`: web API framework.
2. `uvicorn`: ASGI server for FastAPI.
3. `python-dotenv`: loads `.env` values locally.
4. `openai`: OpenAI API client for embeddings and chat completions.

### `backend/utils/__init__.py`

One-line docstring: `Shared utilities package`. It makes `backend.utils` importable and documents the package purpose.

### `backend/utils/vector_math.py`

This file contains vector helper functions.

1. Imports `math` and `List`.
2. `l2_normalize(v)` calculates vector length as square root of sum of squares.
3. If norm is zero, it returns the input unchanged to avoid division by zero.
4. Otherwise it divides every coordinate by the norm.
5. `cosine_similarity(v1, v2)` computes dot product with `zip`.
6. It computes both vector norms.
7. If either norm is zero, similarity is `0.0`.
8. Otherwise it returns dot divided by both norms.

Because embeddings are already normalized in multiple places, cosine similarity often acts like a dot product, but the function is still safe for non-normalized inputs.

### `backend/intent/demo_intent.py`

This is the deterministic fallback classifier.

Line-by-line logic:

1. `detect_intent_demo(message)` lowercases user text.
2. If text mentions canceling after shipping/shipment, return `CANCEL_AFTER_SHIP`.
3. If text contains cancel/cancellation, return `ORDER_CANCELLATION`.
4. If text contains return/refund/exchange/policy, return `RETURN_REQUEST`.
5. If text contains specific refund-status phrases, return `REFUND_STATUS`.
6. If text contains payment status/payment/transaction, return `PAYMENT_STATUS`.
7. If text contains delivery-time phrases, return `DELIVERY_TIME`.
8. If text contains stock/availability/product-name wording, return `INVENTORY_CHECK`.
9. If text contains order/delivery/track/delayed, return `ORDER_STATUS`.
10. If text contains complaint/issue/problem/frustrated, return `COMPLAINT`.
11. Otherwise return `OUT_OF_SCOPE`.

Important behavior note: order matters. Because the generic return/refund rule appears before the specific refund-status rule, some refund-status messages can classify as `RETURN_REQUEST` in demo mode.

### `backend/intent/llm_intent.py`

This file uses OpenAI for intent classification.

Line groups:

1. Imports `os` and `OpenAI`.
2. `detect_intent_llm(message)` reads `OPENAI_API_KEY`.
3. If missing, it raises `RuntimeError`.
4. It creates an OpenAI client with the key.
5. It builds a two-message prompt: system instructions plus user content.
6. The system prompt lists the only allowed intent labels.
7. It calls `client.chat.completions.create()` with `gpt-4o-mini`.
8. It returns the stripped text from the first choice.

The function returns a plain string, not JSON.

### `backend/intent/intent_router.py`

This file wraps both intent classifiers into a stable schema.

Important line groups:

1. Imports typing helpers, `os`, and `logging`.
2. Imports both LLM and demo classifiers.
3. Creates logger `INTENT_ROUTER`.
4. `_normalize_intent()` converts raw classifier output into a dict.
5. If intent is empty or `OUT_OF_SCOPE`, it returns:

```json
{
  "status": "REFUSAL",
  "intent": null,
  "confidence": 0.0,
  "source": "<source>"
}
```

6. Otherwise it returns:

```json
{
  "status": "PASS",
  "intent": "<intent>",
  "confidence": 0.7,
  "source": "<source>"
}
```

7. `detect_intent(user_query)` rejects blank input immediately.
8. It reads `INTENT_MODE` at runtime, so the evaluation runner can override it.
9. If `INTENT_MODE=LLM`, it calls `detect_intent_llm()`.
10. If the LLM fails, it logs the exception, falls back to demo rules, and marks source as `rules`.
11. It defensively handles raw intent output as dict, string, or unknown type.
12. If `INTENT_MODE` is not `LLM`, it uses `detect_intent_demo()`.
13. A final outer `except` catches all router errors and returns a safe refusal schema.

### `backend/rag/__init__.py`

Empty file. It marks `backend.rag` as an importable package.

### `backend/rag/capability_guard.py`

Despite the filename, this module does not enforce text guardrails. It loads intent capability levels.

Line groups:

1. Imports `json` and `os`.
2. Uses module global `_CAPABILITIES` as a cache.
3. `_load_capabilities()` exits early if already loaded.
4. It resolves `backend/kb/faq_capabilities.json`.
5. It loads the JSON into `_CAPABILITIES`.
6. `determine_capability(intent)` returns `L3` if intent is empty.
7. It loads the capability map on demand.
8. It returns the configured capability or defaults unknown intents to `L3`.

Naming note: text-based `capability_guard()` lives in `l1_router.py`; this file handles capability lookup.

### `backend/rag/chunking.py`

This is a small utility for raw FAQ text.

1. Imports `List`.
2. `load_faqs(file_path)` opens a UTF-8 file and returns all text.
3. `chunk_faqs(raw_text)` splits raw text on newline.
4. It strips each line.
5. Blank lines end the current Q&A chunk.
6. Nonblank lines are appended to `current_chunk`.
7. Completed chunks are joined with spaces.
8. It catches the final chunk if the file has no trailing blank line.
9. It returns a list of chunks.

Current `faqs_customer.txt` has one question per line and no blank Q&A blocks, so this script would create one combined chunk unless blank lines are introduced between entries.

### `backend/rag/embeddings.py`

This script generates `backend/data/faq_embeddings.json`.

Important line groups:

1. Loads `.env`, creates an OpenAI client, and defines paths relative to `backend`.
2. Uses `text-embedding-3-small`.
3. `embed(text)` rejects execution in `EVAL_MODE=true`.
4. `embed(text)` calls OpenAI embeddings, extracts the first embedding, and L2-normalizes it.
5. `load_kb()` loads canonical FAQs and aliases.
6. `generate_embeddings()` creates an output list.
7. It embeds every canonical question first.
8. It loops over alias entries next.
9. For each alias key, it verifies a matching canonical FAQ exists.
10. It selects skeleton aliases with four or fewer words.
11. It appends the lowercase canonical question.
12. It deduplicates skeletons with `set`.
13. It embeds each skeleton alias and stores `faq_key`, `text`, and `embedding`.
14. It creates the output directory if needed.
15. It writes pretty JSON with `indent=2`.
16. If run as a script, it calls `generate_embeddings()`.

The printed status strings contain non-ASCII symbols in the current file; they are only console output.

### `backend/rag/retrieval.py`

This file performs semantic retrieval.

Important line groups:

1. Imports JSON/path/logging/OpenAI/dotenv and vector helpers.
2. Calls `load_dotenv()`.
3. Creates a default OpenAI client.
4. Sets `EMBEDDINGS_PATH` to `backend/data/faq_embeddings.json`.
5. `load_faq_embeddings()` opens the embedding JSON.
6. If loading fails, it logs and returns an empty list.
7. It L2-normalizes every stored embedding before returning.
8. `embed_user_query(query)` skips external API calls in `EVAL_MODE=true`.
9. Otherwise it calls OpenAI embeddings with `text-embedding-3-small`.
10. If the embedding call fails, it logs and returns `None`.
11. `retrieve_relevant_faqs()` loads embeddings if not provided.
12. It embeds the user query.
13. If there is no query embedding, it returns an empty list.
14. It lowers threshold for short queries:
   - 1-2 words: threshold minus 0.20, minimum 0.40.
   - 3-4 words: threshold minus 0.10, minimum 0.50.
   - longer: original threshold.
15. It scores each FAQ with cosine similarity.
16. It keeps only results above dynamic threshold.
17. It sorts descending by score.
18. It returns only the top `top_k`.

Performance note: embeddings are reloaded and normalized on every retrieval call.

### `backend/rag/rag_answer.py`

This file turns approved context into final natural language.

Important line groups:

1. Imports OpenAI, logging, regex, and `os`.
2. Creates an OpenAI client from `OPENAI_API_KEY`.
3. Defines regexes for numbers and alphanumeric ID-like tokens.
4. `_extract_numbers()` returns all numeric substrings.
5. `_extract_id_tokens()` returns ID-like tokens lowercased.
6. `_has_fact_drift(context, output)` compares number sets and ID-token sets.
7. `generate_rag_answer(user_query, context)` is the public function.
8. If `EVAL_MODE=true`, it returns context directly.
9. If context is empty, it returns a fixed no-information refusal without an LLM call.
10. It builds a strict system prompt forbidding new facts.
11. It builds a user prompt with the original user question and approved factual context.
12. It calls `gpt-4o-mini` with temperature `0.0` and `max_tokens=200`.
13. On any LLM exception, it logs and returns raw context.
14. If fact drift is detected, it returns raw context.
15. If the LLM output contains `sorry`, it returns raw context to prevent improper refusal.
16. Otherwise it returns the LLM output.

### `backend/rag/l1_router.py`

This file is the deterministic FAQ router.

Important line groups:

1. Imports regex, JSON, logging, paths, typing, and semantic retrieval.
2. Loads three KB files at import time:
   - `canonical_faqs.json`
   - `faq_aliases.json`
   - `faq_capabilities.json`
3. `_load_json_safe()` logs and returns a default if a KB file cannot load.
4. `normalize(text)` lowercases, strips, removes punctuation, compacts whitespace, and applies a simple replacement-based lemmatizer.
5. `capability_guard(q)` rejects unsupported/unsafe text patterns.
6. `is_multi_intent(q)` rejects `and`, `&`, and comma.
7. `is_condition_query(q)` rejects edge-case trap words such as opened/damaged/broken/45.
8. `is_out_of_scope(q)` rejects sell/buy/price/cost/weather.
9. `is_noise(q)` rejects tiny or nonalphabetic input.
10. `NEGATIVE_KEYWORDS` maps FAQ keys to words that should prevent that FAQ from matching.
11. `has_negative_keywords()` checks if a query contains a blocked word for a candidate FAQ.
12. `match_exact(q)` compares normalized query against normalized canonical questions.
13. `match_alias(q)` computes token-overlap ratio against each alias.
14. Alias match skips candidates with negative keywords.
15. Alias match requires ratio >= 0.65.
16. Alias candidates sort by ratio and overlap.
17. `match_semantic(q)` calls `retrieve_relevant_faqs()` with threshold `0.75` and top 5.
18. Semantic match filters candidates to capability `L1` only.
19. Semantic match also applies negative keywords.
20. Semantic match returns the best candidate with KB answer text.
21. `l1_router(user_query)` is the public function.
22. It rejects blank input.
23. It normalizes the query.
24. It applies capability guard and general guardrails.
25. It tries exact match first.
26. It tries semantic match second.
27. It tries alias match last.
28. It returns `None` if nothing safely matches.

Important design detail: comments say priority is exact -> semantic -> alias, and the code follows that order.

> **Capability guard runs in TWO places (important).** `capability_guard()` is defined here in `l1_router.py` and is invoked twice in the request path:
> 1. **L1 pre-filter** — inside `l1_router()` at l1_router.py:357, on the *normalized* query, so unsafe/unsupported phrasing never reaches exact/semantic/alias matching.
> 2. **Pre-LLM-fallback** — `rag_service.py` imports the same function (`from backend.rag.l1_router import ... capability_guard  # guardrails reused before LLM fallback`) and calls it again at rag_service.py:630 on `query.lower()` *after* L1 missed and before `detect_intent()`. This stops a guard-violating query from ever reaching the LLM intent classifier / L2.
>
> The two calls differ slightly in input: the L1 pre-filter passes the fully `normalize()`-d query (punctuation stripped, lemmatized), while the fallback passes only `query.lower()`. Both share the same pattern list.

### `backend/rag/rag_service.py`

This is the central brain of the application.

#### Imports And Logging

1. Imports L1 router and text capability guard.
2. Imports intent detection, capability lookup, system routing, and answer generation.
3. Imports JSON, UUID, regex, OS, logging, and `Path`.
4. Creates normal and debug loggers.
5. `dbg(stage, **kwargs)` writes structured debug JSON.
6. `_log_turn()` logs PII-safe high-level metadata: turn ID, session ID, FAQ key, score, intent, response type, source, and eval mode.
7. `_respond()` applies deterministic tone, logs the turn, and returns the response dict.

Note: `_log_turn()` avoids user text, but `dbg("ENTITIES", text=query, ...)` includes raw user text when debug logging is enabled. Treat debug logs carefully.

#### Entity Extraction

1. `ORDER_ID_REGEX` catches any 4+ digit sequence.
2. `TRANSACTION_ID_REGEX` catches words after txn/transaction/payment/reference/ref.
3. `QUOTED_PRODUCT_REGEX` catches quoted product names.
4. `PRODUCT_NAME_REGEX` catches `product name:` or `item name:` patterns.
5. `extract_entities(text)` tries order ID first.
6. It then tries transaction ID and requires at least one digit.
7. It tries quoted product name first, then product-name pattern.
8. It trims product names at words like in stock/available/please/now/currently.
9. It accepts product names only if they contain at least one letter.

#### Session State And Constants

1. `_SESSIONS` is a module-level in-memory dict.
2. Acceptance words include yes/ok/sure/please/yeah/yep.
3. Decline words include no/nope/nah/not now/later.
4. Refusal messages are fixed constants.
5. `DEFAULT_USER_NAME` comes from env or defaults to `Dishank`.
6. Greeting words include hi/hello/hey and day greetings.
7. Filler words are ignored for ambiguity detection.
8. Support keywords detect human-support requests.
9. Compensation keywords detect late-delivery compensation requests.

#### Clarification Menus

1. `CLARIFY_MENUS` defines menu options for ambiguous words.
2. `CLARIFY_KEYWORDS` maps follow-up wording to one of those options.
3. `CLARIFY_OPTION_QUERY` maps selected menu options back into canonical query text.
4. `_clarify_key(text)` triggers only on very short generic inputs like `order` or `my order`.
5. `_build_clarify_message(key)` produces the menu text.
6. `_resolve_clarify_reply(key, text)` maps the user's reply to an option or `__freeform__`.
7. `_option_to_query(option)` converts option labels into query strings for normal routing.

#### KB Loading And Slot Validation

1. `BASE_DIR` resolves to `backend`.
2. `KB_DIR` resolves to `backend/kb`.
3. `_load_json_safe()` loads JSON and logs failures.
4. `INTENT_SLOTS`, `SLOT_VALIDATIONS`, and `FAQ_CAPABILITIES` load at import time.
5. `_get_session(session_id)` creates default session state if needed.
6. Session state tracks:
   - `pending_intent`
   - `awaiting_intent`
   - `awaiting_turn`
   - `l1_entities`
   - `slots`
   - `turn`
   - `awaiting_followup`
   - `awaiting_clarify`
   - `awaiting_freeform`
   - `clarify_context`
7. `_validate_slot(slot, value)` checks empty values first.
8. Regex validation uses `re.fullmatch`.
9. Min-length validation checks string length.
10. Unknown validation types fail closed.

#### User-Text Helpers

1. `_is_acceptance()` checks whether any lowercased token is an acceptance word.
2. `_is_decline()` checks whether any lowercased token is a decline word.
3. `_is_greeting()` strips nonletters and allows repeated-letter greetings like `hiiii`.
4. `_get_user_name()` trims optional `user_name` and falls back to default.
5. `_is_support_request()` checks support keywords.
6. `_is_compensation_request()` checks explicit compensation wording or compensation near delay/order words.

#### Tone Wrapper

`_apply_tone(response)` adjusts messages by response type:

1. `GREETING`, `ANSWER`, and `CLARIFY` are left mostly unchanged.
2. `SLOT_REQUEST` gets `Sure, ` prefixed.
3. `SYSTEM_RESPONSE` gets `Here is the update:\n` prefixed.
4. `REFUSAL` with source `L3` keeps or sets human-support wording.
5. Other refusals become a longer safe fallback mentioning supported domains and support contact.
6. It writes the final message back into `response["message"]`.

#### `answer_with_rag()`

This is the main function.

Step-by-step:

1. Creates a UUID session ID if none is provided.
2. Loads session state.
3. Increments turn counter.
4. Computes `eval_pure_l2`.
5. Computes `l2_enabled` as `eval_pure_l2` or `L2_ENABLED=true`.
6. If awaiting follow-up:
   - acceptance returns `Sure, what do you need help with?`
   - decline returns a thank-you/goodbye message
   - other text clears follow-up and continues normal routing
7. Greeting returns immediately with personalized greeting.
8. Human-support request returns L3 refusal.
9. Compensation request returns L3 refusal.
10. If awaiting clarification, it resolves the user's choice.
11. `Something else` sets freeform mode.
12. A resolved option rewrites `query` into a canonical query phrase.
13. If awaiting freeform, it may still resolve a clearer follow-up into a menu option.
14. If pure L2 or L2 disabled, it clears stale L2/CTA session state.
15. It extracts entities from the current query.
16. It writes debug state logs.
17. It triggers ambiguity clarification before L1 if there is no active intent and no entities.
18. If not pure L2, it calls `l1_router(query)`.
19. If L1 matches, it gets `faq_key` and capability.
20. It rephrases the approved FAQ answer.
21. If FAQ is L2-capable and L2 is enabled:
   - stores `awaiting_intent`
   - stores turn number
   - buffers entities from the L1 turn
   - returns L1 answer plus CTA
22. If FAQ is plain L1:
   - sets `awaiting_followup`
   - returns L1 answer plus `Do you need any other help?`
23. If L2 is enabled and awaiting an intent:
   - validates the intent has slot config
   - expires the CTA after one turn
   - accepts direct entity input
   - accepts yes/ok confirmation
   - allows direct product-name slot input for inventory
24. If L2 is enabled and `pending_intent` exists:
   - verifies slot config
   - merges newly extracted entities
   - validates current raw query as a missing slot if possible
   - prompts if slots are missing
   - calls `route_system_intent()` when all slots exist
   - clears pending state
   - sets follow-up state
   - returns a rephrased system response
25. If no L1/L2 path works, it applies text capability guard.
26. If L2 is disabled, it refuses safely.
27. If L2 is enabled, it calls `detect_intent()` as last resort.
28. If intent detection refuses, it refuses safely.
29. It maps external intent labels to internal intent keys.
30. `FAQ` is refused because L1 already failed.
31. It checks capability with `determine_capability()`.
32. `L3` returns human-support refusal.
33. If intent has no slot config, it refuses.
34. Otherwise it starts pending L2 state and returns the configured slot prompt.

### `backend/rag/test_chunking.py`

This is a manual script.

1. Imports `load_faqs` and `chunk_faqs`.
2. Points `faq_path` to `backend/data/faqs_customer.txt`.
3. Loads raw text.
4. Chunks it.
5. Prints the total count.
6. Loops through chunks and prints each one with a header.

It is not an automated pytest file despite the `test_` name.

### `backend/systems/system_router.py`

This file maps L2 intents to handlers.

Important line groups:

1. Imports JSON/OS and mock clients.
2. Defines `BASE_DIR` as `backend/kb`.
3. `load_json(filename)` loads a KB JSON file safely.
4. `INTENT_SLOTS` loads slot config.
5. `HANDLERS` starts empty and is filled explicitly at the bottom.
6. `route_system_intent(intent, slots)` is the public router.
7. It looks up the intent in `INTENT_SLOTS`.
8. If no slot config exists, it returns a generic "need more information" message.
9. It computes missing required slots.
10. If any are missing, it returns a defensive missing-slot message.
11. It reads handler name from slot config.
12. It finds the handler in the `HANDLERS` registry.
13. If missing, it returns safe support-contact text.
14. It calls the handler inside a try/except.
15. Any handler exception returns safe support-contact text.
16. Handler functions each read a slot and call the right client:
   - order status, cancellation, delivery time, delay, return, refund -> OMS.
   - inventory -> WMS.
   - payment status -> Payments.
   - complaint raise -> CRM.
17. `HANDLERS.update()` registers handler names that match `intent_slots.json`.

### `backend/systems/clients/__init__.py`

One-line docstring: `System adapter clients (mock-backed for now).`

### `backend/systems/clients/oms_client.py`

This is the mock Order Management System adapter.

Line groups:

1. Reads `USE_MOCKS`, timeout, retry max, and retry backoff from env.
2. Creates logger `OMS_CLIENT`.
3. `_call_real_api(operation)` logs the operation and raises `NotImplementedError`.
4. `get_order_status(order_id)` logs and returns processing/shipping ETA mock text.
5. `cancel_order(order_id)` returns cancellation/refund-initiation mock text.
6. `get_delivery_time(order_id)` returns delivery-window mock text.
7. `handle_order_delay(order_id)` returns delay/explanation mock text.
8. `initiate_return(order_id)` returns pickup/return mock text.
9. `get_refund_status(order_id)` returns refund-processing mock text.
10. If `USE_MOCKS=false`, all public functions delegate to `_call_real_api()`, which currently raises.

### `backend/systems/clients/wms_client.py`

This is the mock Warehouse Management System adapter.

1. Reads mock and timeout/retry env vars.
2. `_call_real_api()` raises because real integration is not implemented.
3. `check_inventory(product_name)` returns an in-stock mock message when mocks are enabled.

### `backend/systems/clients/payments_client.py`

This is the mock payments adapter.

1. Reads mock and timeout/retry env vars.
2. `_call_real_api()` raises because real integration is not implemented.
3. `get_payment_status(order_id)` returns a successful-payment mock message when mocks are enabled.

### `backend/systems/clients/crm_client.py`

This is the mock CRM adapter.

1. Reads mock and timeout/retry env vars.
2. `_call_real_api()` raises because real integration is not implemented.
3. `raise_complaint(order_id)` creates a mock ticket ID using the last four order ID digits.
4. It returns a complaint-registration message and 24-hour contact expectation.

### `backend/kb/canonical_faqs.json`

This is the approved source of FAQ truth.

Structure:

```json
{
  "<faq_key>": {
    "question": "<canonical question>",
    "answer": "<approved answer>"
  }
}
```

It contains 21 FAQ keys:

1. `order_status`
2. `delivery_time`
3. `order_delay`
4. `order_cancellation`
5. `cancel_after_ship`
6. `return_policy`
7. `return_process`
8. `return_eligibility`
9. `refund_timeline`
10. `payment_success_not_confirmed`
11. `payment_failed_deducted`
12. `payment_methods`
13. `inventory_check`
14. `restock_info`
15. `breed_specific_products`
16. `grooming_services`
17. `vet_services`
18. `store_opening`
19. `home_delivery`
20. `customer_support`
21. `complaint_resolution`

Every entry is data, not executable code. The `question` is used for exact matching and embedding generation. The `answer` is the only factual context the answer generator may rephrase.

### `backend/kb/faq_aliases.json`

This expands the phrasing that can map to each canonical FAQ.

Structure:

```json
{
  "<faq_key>": {
    "canonical_faq": "<optional human label>",
    "aliases": ["phrase 1", "phrase 2"]
  }
}
```

It contains 21 keys and 498 alias phrases total.

How it is used:

1. `l1_router.match_alias()` normalizes each alias and compares word overlap with the user query.
2. `embeddings.py` only embeds skeleton aliases with four words or fewer.
3. Canonical FAQ keys must match `canonical_faqs.json`; otherwise `embeddings.py` skips aliases for missing keys.

### `backend/kb/faq_capabilities.json`

This file decides what the bot is allowed to do with each FAQ/intent key.

Examples:

1. `order_status`: `L2`
2. `delivery_time`: `L1_OR_L2`
3. `return_policy`: `L1`
4. `cancel_after_ship`: `L3`
5. `complaint_raise`: `L2`

How it is used:

1. `rag_service.py` uses FAQ capabilities after L1 matches.
2. `capability_guard.py` uses the same file to classify last-resort intents.
3. `l1_router.py` filters semantic retrieval to L1-only candidates.

### `backend/kb/intent_slots.json`

This file defines L2 slot contracts.

Structure:

```json
{
  "<intent_key>": {
    "required_slots": ["slot_name"],
    "prompt": "<slot request text>",
    "handler": "<handler function name>"
  }
}
```

Configured L2 intents:

1. `order_status`: requires `order_id`, handled by `handle_order_status`.
2. `order_cancellation`: requires `order_id`, handled by `handle_order_cancellation`.
3. `refund_status`: requires `order_id`, handled by `handle_refund_status`.
4. `return_request`: requires `order_id`, handled by `handle_return_request`.
5. `inventory_check`: requires `product_name`, handled by `handle_inventory_check`.
6. `delivery_time`: requires `order_id`, handled by `handle_delivery_time`.
7. `payment_status`: requires `order_id`, handled by `handle_payment_status`.
8. `complaint_raise`: requires `order_id`, handled by `handle_complaint_raise`.

The `prompt` strings are user-facing deterministic prompts.

### `backend/kb/slot_validations.json`

This file defines validation rules for extracted or user-provided slots.

1. `order_id`: regex `^[0-9]{4,}$`, so only four or more digits.
2. `product_name`: min length 2.
3. `transaction_id`: regex `^[A-Za-z0-9]{4,}$`, though no current L2 intent requires it.

### `backend/data/faqs_customer.txt`

Plain-text list of the 21 canonical FAQ questions.

It is useful for manual chunking and human inspection. It is not the runtime source of truth; runtime answers come from `canonical_faqs.json`.

### `backend/data/faq_embeddings.json`

Generated embedding cache.

Parsed structure:

1. Top-level JSON array.
2. 376 objects.
3. Every object has:
   - `faq_key`
   - `text`
   - `embedding`
4. Every embedding has 1536 numeric coordinates.
5. No empty `text` values found.
6. No missing `embedding` values found.

Distribution by FAQ key:

| FAQ key | Vector count |
|---|---:|
| `breed_specific_products` | 19 |
| `cancel_after_ship` | 17 |
| `complaint_resolution` | 16 |
| `customer_support` | 24 |
| `delivery_time` | 26 |
| `grooming_services` | 21 |
| `home_delivery` | 14 |
| `inventory_check` | 16 |
| `order_cancellation` | 20 |
| `order_delay` | 22 |
| `order_status` | 28 |
| `payment_failed_deducted` | 13 |
| `payment_methods` | 15 |
| `payment_success_not_confirmed` | 4 |
| `refund_timeline` | 14 |
| `restock_info` | 16 |
| `return_eligibility` | 16 |
| `return_policy` | 28 |
| `return_process` | 10 |
| `store_opening` | 15 |
| `vet_services` | 22 |

Line-by-line meaning of the repeated structure:

1. `[` opens the array.
2. `{` opens one vector record.
3. `"faq_key": "...",` links this vector to a canonical FAQ key.
4. `"text": "...",` stores the canonical question or alias phrase that was embedded.
5. `"embedding": [` opens the vector.
6. Each following float line is one coordinate in the 1536-dimensional vector.
7. `]` closes the vector.
8. `}` closes the record.
9. Commas separate records.
10. Final `]` closes the file.

Business logic is not inside the floats; logic lives in `embeddings.py`, `retrieval.py`, and `l1_router.py`.

### `evaluation/__init__.py`

Empty package marker for evaluation utilities.

### `evaluation/run_evaluation.py`

This is the CLI evaluation runner.

Important line groups:

1. Imports JSON, argparse, OS, `answer_with_rag`, and `l1_router`.
2. `load_test_suite(path)` loads JSON.
3. It validates the file is an object with a list under `tests`.
4. `classify_output(response)` converts service responses into labels.
5. It recognizes `CLARIFY`, `GREETING`, `ANSWER`, `REFUSAL`, `SLOT_REQUEST`, and `SYSTEM_RESPONSE`.
6. `run_suite()` accepts mode flags:
   - `mode`: `l1` or `l2`
   - `strict`
   - `hybrid`
   - `pure_l2`
7. It forces deterministic eval env:
   - `EVAL_MODE=true`
   - `INTENT_MODE=DEMO`
8. For L1 mode, it disables L2 and pure L2.
9. For L2 mode, it enables L2 and optionally pure L2.
10. It loops through tests, printing ID and query.
11. In strict L1 mode, it bypasses full `rag_service` and calls `l1_router()` directly.
12. Otherwise it calls `answer_with_rag()`.
13. L1 assertions compare predicted type and, in strict mode, FAQ key.
14. L2 assertions compare expected type and source if provided.
15. It prints pass/fail details and collects failures.
16. `main()` defines CLI arguments.
17. L1 strict mode selects `test_cases_v1_strict.json`.
18. L1 non-strict selects `test_cases_v1.json`.
19. L2 hybrid selects `test_cases_v2_hybrid.json`.
20. L2 non-hybrid selects `test_cases_v2.json` and forces `pure_l2`.
21. It prints a summary and failure details.

Testing gap: `test_cases_v2.json` contains `expected_system` and `expected_slots`, but the runner currently does not assert those fields.

Small robustness gap: `classify_output(response)` returns two values when `response is None`, while callers unpack three values. In normal service behavior this likely does not occur, but it is an edge-case bug.

### `evaluation/test_cases_v1.json`

Broad L1 behavior suite.

Metadata:

1. Version `9.0`.
2. Capability level `L1`.
3. 63 tests.

It tests:

1. FAQ answers for order status, delivery time, order delay, cancellation, returns, refunds, payments, inventory, services, stores, delivery, support, and complaints.
2. Trap/refusal cases such as same-day delivery, cancel all, return after 90 days, instant refund, crypto, and noise.
3. Clarification cases for ambiguous terms like `order`, `payment`, `refund`, `return`, `delivery`, and `complaint`.

### `evaluation/test_cases_v1_strict.json`

Strict L1 suite.

Metadata:

1. Version `10.0`.
2. Capability level `L1`.
3. 53 tests.

It validates both response type and `expected_faq_key`. This catches wrong FAQ matches that would still be counted as an answer in the broad suite.

Clarification cases are not included here.

### `evaluation/test_cases_v2.json`

Pure L2 suite.

Metadata:

1. Version `1.2`.
2. Capability level `L2`.
3. 17 tests.

It expects slot prompts or refusals for transactional queries:

1. Order status.
2. Order cancellation.
3. Return request.
4. Refund status.
5. Inventory check.
6. Delivery time.
7. Payment status.
8. Complaint raise.
9. Cancel-after-ship.
10. Bulk cancel.
11. Noise.

The runner forces pure L2 for this suite, so L1 answers do not accidentally pass.

### `evaluation/test_cases_v2_hybrid.json`

Hybrid L1/L2 suite.

Metadata:

1. Version `2.1_hybrid`.
2. Capability level `L2`.
3. 35 tests.

It expects many queries to answer from L1 first with source `L1`, and risky cases to refuse with source `L3` or `REFUSAL`.

This suite validates the current design where L1 can answer before explicit opt-in to L2.

### `frontend/index.html`

This is a complete static frontend.

#### HTML Head

1. Declares HTML5 document and English language.
2. Sets UTF-8 charset.
3. Sets responsive viewport.
4. Title is `Simple Chatbot`.
5. Loads Inter font from Google Fonts.
6. Contains all CSS inline.

#### CSS

1. Defines color variables for background, card, muted text, accent, user bubble, bot bubble, and max width.
2. Uses global `box-sizing: border-box`.
3. Makes body full height.
4. Centers the chat panel on a dark radial/linear gradient background.
5. Defines responsive breakpoints for desktop/tablet/mobile.
6. Hides the sidebar.
7. Styles the main panel with translucent background, border, radius, blur, and shadow.
8. Styles header, logo, title, subtitle, and disclaimer.
9. Styles message area with fixed height and scroll.
10. Styles bot/user messages, bubbles, avatars, composer, textarea, send button, and typing placeholder.

#### Body

1. `.wrap` contains the main panel.
2. Header displays logo `ZC`, title `Zigly Chatbot`, subtitle `FAQ-only support assistant`, and disclaimer.
3. `#messages` is the live message log.
4. Composer contains `#userInput` textarea and `#sendBtn`.

#### JavaScript

1. Creates `sessionId` using `crypto.randomUUID()` if available, otherwise a timestamp fallback.
2. Gets DOM references for messages, input, and send button.
3. `formatMessage(text)` converts newline text and dash bullets into simple HTML.
4. `appendMessage(role, text)` creates a row, bubble, avatar, appends it, scrolls to bottom, and returns the wrapper.
5. `sendMessage()` trims input and exits on empty.
6. It clears input and disables the send button.
7. It appends the user's escaped message.
8. It appends a temporary typing bubble.
9. It sends fetch request to `http://127.0.0.1:8000/chat`.
10. Headers include JSON content type and `session-id`.
11. Body includes only `{ message }`; it does not currently send `user_name`.
12. On non-OK response, it throws a network error.
13. On success, it removes typing and appends escaped `data.reply`.
14. On failure, it removes typing and appends fixed connection-error text.
15. Finally it re-enables the send button.
16. `escapeHtml()` replaces unsafe HTML characters.
17. Click on send calls `sendMessage()`.
18. Enter sends, Shift+Enter creates a newline.
19. Initial bot welcome is appended at load.

Security note: user and bot text are escaped before being passed to `formatMessage()`, which reduces HTML injection risk while still allowing generated bullet formatting.

### `docs/ARCHITECTURE.md`

Existing architecture document.

It explains:

1. System purpose and summary.
2. Capability milestones.
3. Current-state gaps.
4. Data, LLM, RAG, inference, tone, clarification, L2, entity, guardrail, session, evaluation, and frontend layers.
5. High-level execution flow.
6. Stability gates.
7. L1-only launch checklist.

Notable doc drift:

1. It mentions `backend/kb/faq_embeddings.json`, but the actual file path is `backend/data/faq_embeddings.json`.
2. Some sections say tone/clarification are "to be implemented", while `rag_service.py` already implements them.

### `docs/ENGINEERING_NOTES.md`

Existing engineering notes.

It tracks:

1. Completed fixes.
2. Active fixes.
3. Deferred fixes.
4. Phase 2 exit criteria.
5. KB expansion process.
6. Production KB lock process.
7. Staged rollout runbook.
8. UX policy notes.
9. Runtime switch behavior.
10. JSON notes.
11. Fail-safe fallbacks.
12. Async migration guidance.

This file is the best current source for "what has been done" and "what is intentionally deferred."

### `docs/EXECUTION_CHECKLIST.md`

Existing daily execution log.

It contains:

1. Update rules.
2. Daily entry template.
3. Entries for 2026-02-26, 2026-03-02, and 2026-03-03.
4. Completed work snapshots.
5. Stability gate snapshots.
6. Next-step notes.

Latest recorded status says v1, v1_strict, v2, and v2_hybrid regression suites were passing in `EVAL_MODE=true`.

### `docs/ROADMAP.md`

Existing detailed roadmap.

It covers:

1. Stability gates.
2. L1-only launch checklist.
3. Capability levels.
4. Industry gaps.
5. Phase 0 through Phase 10 plans.
6. Completed stabilization work.
7. Deferred fixes.
8. Production hardening, observability, scaling, memory, integrations, and MLOps plans.

This is planning documentation, not runtime code.

## What Is Done And Working

Based on the code and existing docs, the current working pieces are:

1. FastAPI `/chat` endpoint exists and delegates to one orchestration function.
2. Static frontend can call the backend and preserve session ID per browser tab.
3. L1 FAQ exact and alias routing are deterministic.
4. Semantic retrieval exists when OpenAI embeddings are available and `EVAL_MODE` is false.
5. LLM answer generation is context-bound and has drift fallback checks.
6. Demo intent fallback exists when LLM intent detection fails or `INTENT_MODE` is not `LLM`.
7. L2 flows can collect slots when enabled.
8. System routing uses an explicit handler registry instead of dynamic function calls.
9. OMS, WMS, Payments, and CRM mock clients return deterministic messages.
10. Human-support and compensation requests are handled as L3 support/refusal paths.
11. Ambiguity clarification menus are deterministic.
12. Greeting and follow-up flows are deterministic.
13. Evaluation runner controls env flags so tests are not dependent on `.env`.
14. Existing docs record architecture, roadmap, execution history, and deferred work.

## Important Gaps And Risks

These are the things to understand before treating the project as production-ready.

1. Real OMS/WMS/Payments/CRM APIs are not implemented. Mocks are used by default.
2. `USE_MOCKS=false` raises `NotImplementedError` inside clients, which system router catches as safe support text.
3. Embeddings are loaded and normalized on every semantic retrieval call. This is simple but inefficient.
4. Session state is in-memory only. Multiple workers or restarts will lose sessions.
5. There is no session TTL cleanup.
6. `EVAL_MODE=true` disables semantic retrieval because query embeddings are skipped.
7. `rag_answer.py` and `retrieval.py` instantiate OpenAI clients at import time. If no key is available, verify behavior in your installed OpenAI library version.
8. Debug logs can include raw user query text through `dbg()`.
9. L2 pure tests do not currently assert expected system or slot fields.
10. Demo intent rule ordering can classify refund-status text as return request because generic refund matching happens first.
11. Existing architecture docs have small drift against current code, especially embedding path and implemented tone/clarification.
12. The frontend hardcodes backend URL `http://127.0.0.1:8000/chat`.
13. CORS allows all origins, which is convenient locally but should be restricted before production.
14. No rate limiting, queueing, monitoring dashboard, or durable logs are implemented yet.

## How To Run Locally

From the repo root, install backend dependencies in your chosen environment:

```powershell
pip install -r backend/requirements.txt
```

Start the API:

```powershell
uvicorn backend.main:app --reload
```

Open the frontend:

```text
frontend/index.html
```

The frontend expects the API at:

```text
http://127.0.0.1:8000/chat
```

## How To Run Evaluations

From repo root:

```powershell
python -m evaluation.run_evaluation --mode l1
python -m evaluation.run_evaluation --mode l1 --strict
python -m evaluation.run_evaluation --mode l2
python -m evaluation.run_evaluation --mode l2 --hybrid
```

The runner sets:

1. `EVAL_MODE=true`
2. `INTENT_MODE=DEMO`
3. L1 or L2 flags based on mode

So evaluation behavior should not depend on `.env`.

## Mental Model

Think of the bot as a guarded decision tree with optional LLM polish:

```text
Frontend
  -> FastAPI /chat
  -> answer_with_rag()
  -> deterministic pre-checks
  -> entity extraction
  -> clarification if ambiguous
  -> L1 FAQ exact/semantic/alias
  -> approved answer rephrase
  -> optional L2 CTA and slot collection
  -> mock system adapter
  -> safe refusal if no allowed path
```

The project is designed to keep business facts in JSON, risky decisions in deterministic code, and LLM usage constrained to classification or rephrasing.

## Verification Addendum (added during code-vs-doc audit)

This section was added after tracing the real code. It supersedes any conflicting statement earlier in the document.

### End-to-End Request Trace (real functions, in order)

For a single user message, the call order is:

1. `frontend/index.html` `sendMessage()` → `fetch("http://127.0.0.1:8000/chat")` with header `session-id` and body `{ message }` (no `user_name` is sent by the current frontend, even though the API accepts it).
2. `backend/main.py` `chat(request, session_id)` → `answer_with_rag(user_query, session_id=..., user_name=request.user_name)` inside a try/except; on any exception returns `{"reply": "...internal error..."}`.
3. `rag_service.answer_with_rag()` runs these checks **in code order** (each `return` goes through `_respond()` → `_apply_tone()` → `_log_turn()`):
   1. session bootstrap: `_get_session()` (creates `_SESSIONS[session_id]` if absent), `session["turn"] += 1`.
   2. compute `eval_pure_l2` (`EVAL_PURE_L2`), `l2_enabled` (`EVAL_PURE_L2` OR `L2_ENABLED`).
   3. `awaiting_followup` branch → acceptance / decline / else (clears flag, falls through).
   4. `_is_greeting()` → `GREETING`.
   5. `_is_support_request()` → `REFUSAL`/`L3`.
   6. `_is_compensation_request()` → `REFUSAL`/`L3`.
   7. `awaiting_clarify` → `_resolve_clarify_reply()`; `__freeform__` sets freeform mode, otherwise rewrites `query` via `_option_to_query()`.
   8. `awaiting_freeform` → may resolve a clearer follow-up into an option.
   9. stale-state cleanup when `eval_pure_l2` or `not l2_enabled`.
   10. `extract_entities(query)` → `dbg("ENTITIES"...)` (this debug line logs raw user text), `dbg("STATE"...)`.
   11. ambiguity clarification: if no `pending_intent`/`awaiting_intent` and `_clarify_key(query)` matches and there are no entities → `CLARIFY` menu.
   12. **L1**: unless `eval_pure_l2`, call `l1_router(query)`:
       - `l1_router` → `normalize()` → `capability_guard()` (guard #1) → `is_multi_intent`/`is_condition_query`/`is_out_of_scope`/`is_noise` → `match_exact` → `match_semantic` (→ `retrieve_relevant_faqs` → `embed_user_query`; returns `[]` in `EVAL_MODE`) → `match_alias`.
       - on a match: `generate_rag_answer(query, l1["answer"])` (LLM rephrase, or raw context in `EVAL_MODE`), then branch on `FAQ_CAPABILITIES[faq_key]`:
         - `L2`/`L1_OR_L2` **and** `l2_enabled` → set `awaiting_intent`/`awaiting_turn`/`l1_entities`, return answer **+ CTA** `"...just say yes."`
         - else → set `awaiting_followup`, return answer + `"Do you need any other help?"`
   13. **AWAITING_INTENT bridge** (only if `l2_enabled` and `awaiting_intent` set): decays after >1 turn; promotes to `pending_intent` on entities, on `_is_acceptance()`, or (inventory only) on a valid direct `product_name`.
   14. **Active L2** (only if `l2_enabled` and `pending_intent` set): merge entities, try to fill first missing slot from raw query via `_validate_slot()`, prompt `SLOT_REQUEST` if still missing, else `route_system_intent(intent, slots)` → mock client → `generate_rag_answer()` wraps the mock text → `SYSTEM_RESPONSE` + follow-up; clears pending state.
   15. **Guard #2**: `capability_guard(query.lower())` → `REFUSAL` if violated.
   16. if `not l2_enabled` → `REFUSAL` (no LLM intent call).
   17. `detect_intent(query)` (intent_router → LLM or demo) → non-`PASS` → `REFUSAL`; map label via `INTENT_MAP`; `FAQ`/`None` → `REFUSAL`; `determine_capability()` `L3` → `REFUSAL`/`L3`; no slot config → `REFUSAL`; else start `pending_intent` and return the configured `SLOT_REQUEST`.
4. `backend/main.py` extracts `response["message"]` and returns `{"reply": message}`.

### Confirmed high-risk items

- **L2 handlers are MOCKS.** `system_router.py` routes to `oms_client`/`wms_client`/`payments_client`/`crm_client`; every client returns hard-coded strings when `USE_MOCKS` (default `true`). With `USE_MOCKS=false`, `_call_real_api()` raises `NotImplementedError`, which `route_system_intent()` catches and converts to a "please contact customer support" string. There are no real CRM/OMS/Payments/WMS integrations, and the per-client `*_TIMEOUT_S`/`*_RETRY_MAX`/`*_RETRY_BACKOFF_S` env vars are only interpolated into the `NotImplementedError` message — no retry/timeout logic exists.
- **Retrieval order & always-rephrase.** Confirmed exact → semantic → alias, and that every L1 hit is LLM-rephrased in non-eval runtime (cost/latency note added in the L1 Flow section).
- **Capability guard double-call.** Confirmed at l1_router.py:357 and rag_service.py:630 (details in the `l1_router.py` section).
- **Session/state.** `_SESSIONS` is a module-global in-memory dict (no TTL, lost on restart, not multi-worker safe). The CTA opt-in bridge is `awaiting_intent` → (`yes` / entity / direct product name) → `pending_intent` → slot fill → execute. Entities actually used end-to-end: `order_id` (all `order_id`-slot intents) and `product_name` (inventory). `transaction_id` is extracted and has a validation rule but **no `intent_slots.json` intent requires it**, so it is currently dead.
- **Tone & clarification are template-based, not LLM.** `_apply_tone()` runs inside `_respond()` on the way out (post-routing, pre-response) and only prefixes/substitutes fixed strings. Clarification (`CLARIFY_MENUS`/`_build_clarify_message`/`_resolve_clarify_reply`) is pure dictionary lookup and runs *before* L1 routing.
- **Eval flags.** `--mode l1` sets `L2_ENABLED=false`, `EVAL_PURE_L2=false`; `--mode l2` sets `L2_ENABLED=true`. `--strict` (L1 only) bypasses `rag_service` and calls `l1_router()` directly, asserting both type and `expected_faq_key`. `--hybrid` selects `test_cases_v2_hybrid.json` and keeps L1 enabled. Non-hybrid `--mode l2` selects `test_cases_v2.json` and **forces `--pure_l2`** (`args.pure_l2 = True`), setting `EVAL_PURE_L2=true`. The runner always forces `EVAL_MODE=true` and `INTENT_MODE=DEMO`. Test counts confirmed: v1=63, v1_strict=53, v2=17, v2_hybrid=35. Suite→file mapping in the doc is correct.

### Additional bugs / gaps found (not in original doc)

1. **`classify_output()` arity bug, plus a dead `faq_key`.** When `response is None` it `return "REFUSAL", None` (two values) but the caller unpacks three: `predicted_type, predicted_faq, predicted_source = classify_output(response)` → would `ValueError`. Separately, it reads `response.get("faq_key")`, but service responses never include a `faq_key` field, so `predicted_faq` is always `None` for `answer_with_rag()` output. This means non-strict L1 FAQ-key checking is effectively a no-op (it only works in `--strict`, which uses `l1_router()` directly).
2. **`expected_system`/`expected_slots` unused.** `test_cases_v2.json` carries these fields but `run_suite()` never asserts them.
3. **OpenAI clients constructed at import time.** `retrieval.py` (`client = OpenAI()`) and `rag_answer.py` (`OpenAI(api_key=os.getenv("OPENAI_API_KEY"))`) instantiate at import. Imports succeed without a key in current SDKs (the key is validated on first request), but this couples import-time behavior to the environment.

### Items where doc and code still disagree — please decide

1. **`docs/ARCHITECTURE.md` drift (pre-existing).** It references `backend/kb/faq_embeddings.json` (real path is `backend/data/faq_embeddings.json`) and calls tone/clarification "to be implemented" though both exist. Do you want me to fix `ARCHITECTURE.md`, or leave it as a historical record? (This walkthrough only documents the drift; I did not edit other docs.)
2. **`match_semantic` docstring says threshold `0.82`** but the call uses `0.75`. Should the docstring be corrected in code (out of scope for this doc-only task) or just noted here?
3. **`faq_capabilities.json` has 25 keys, `canonical_faqs.json` has 21.** The extra four (`return_request`, `refund_status`, `payment_status`, `complaint_raise`) are L2 *intent* keys, not canonical FAQs. The doc's capability counts (16/1/7/1) are correct; flag if you want this FAQ-vs-intent distinction called out more prominently in the capability section.

