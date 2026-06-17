# Architecture Overview

## Purpose
This document defines the system structure in plain terms: what each layer does, why it exists, how it works, when it runs, and where it lives in the codebase.

## System Summary
- What: A stability-first support assistant with deterministic FAQ containment, optional transactional flows, and guarded LLM fallback.
- Why: Reduce failure impact and keep behavior predictable while scaling coverage.
- How: L1 FAQ routing first, CTA bridge to L2, then LLM fallback as last resort.
- When: Phase 0–2 stabilize and validate, Phase 3 expands knowledge, later phases add memory, integrations, and scaling.
- Where: `backend/` for runtime, `backend/kb/` for knowledge, `evaluation/` for testing, `frontend/` for UI.

## Capability Levels (Internal Milestones)
This is an internal staging ladder to avoid skipping stability steps.
- Current: Level 3 - Deterministic Containment RAG (Exact -> Semantic -> Alias, LLM rephrase/fallback only).
- Next: Level 3.5 - ANN-Backed Hybrid RAG (Qdrant/Pinecone) [Roadmap Phase 3.4].
- Then: Level 4 - Context-Aware Memory RAG (history-conditioned retrieval) [Roadmap Phase 4].
- Later: Level 5 - Controlled Agentic RAG (LLM planner + tool gating) [Roadmap Phase 6+].

## Accuracy vs Reality (Current State Gaps)
This section calls out where the system design is ahead of current implementation, so planning remains honest.

1. L2 hard-disable flag is implemented via `L2_ENABLED`.
2. Minimal structured logging is implemented (PII-safe JSON). Full observability remains pending (Phase 8).
3. L1 answers are always rephrased via LLM (cost/latency impact).
4. L2 handlers are currently mock implementations (real APIs are Phase 6).
5. Guardrails run in two places: inside `l1_router.py` (pre-filter) and in `rag_service.py` (post-L1 before LLM).
6. Slot validation is externalized to `slot_validations.json`, and entity extraction uses layered regex patterns.
7. `EVAL_PURE_L2` is an eval toggle, not a production feature flag.
8. KB freeze is a process requirement, not enforced by code.
9. Evaluation tests are still pending policy alignment (Phase 2.2).
10. Deterministic conversational tone and ambiguity clarification are implemented (Phase 2.12).

## Core Foundation
- What: Frozen execution contract and layer responsibilities.
- Why: Prevent architecture drift and regressions.
- How: Documented in `docs/ROADMAP.md` and `docs/ENGINEERING_NOTES.md`.
- When: Phase 0 complete and enforced on every change.
- Where: `docs/ROADMAP.md`, `docs/ENGINEERING_NOTES.md`.

## Data Layer
- What: Knowledge base JSON files and embeddings.
- Why: Stable, auditable source of truth for answers.
- How: Canonical FAQs, aliases, capabilities, intent slots, slot validations, embeddings.
- When: Always in use; expansion in Phase 3 with batch governance.
- Where: `backend/kb/canonical_faqs.json`, `backend/kb/faq_aliases.json`, `backend/kb/faq_capabilities.json`, `backend/kb/intent_slots.json`, `backend/kb/slot_validations.json`, `backend/kb/faq_embeddings.json`.

## LLM Layer
- What: Rephrase and last-resort intent detection.
- Why: Keep responses natural while preserving deterministic containment.
- How: `generate_rag_answer()` rephrases every successful L1 answer; `detect_intent()` is used for fallback.
- When: Every successful L1 match (rephrase) and only after L1 fails (intent fallback).
- Where: `backend/rag/rag_answer.py`, `backend/intent/intent_router.py`.
Note: A stricter JSON-only LLM intent prompt (OUT_OF_SCOPE for ambiguous/multi-intent) is deferred until Phase 5+; it will require eval updates and clarification-flow alignment.

## RAG Pipeline
- What: L1 retrieval and routing.
- Why: Deterministic, low-risk answer selection.
- How: Exact -> semantic -> alias priority.
- When: Every query unless L2 is active or explicitly bypassed.
- Where: `backend/rag/l1_router.py`, `backend/rag/retrieval.py`.

## Inference and Decision Layer
- What: Orchestrates multi-turn flow and state.
- Why: Guarantees containment and explicit user opt-in for transactions.
- How: Session state tracks `awaiting_intent`, `pending_intent`, slots, and entity buffer.
- When: Every chat turn.
- Where: `backend/rag/rag_service.py`.

## Conversational Tone Layer (Deterministic)
- What: Deterministic conversational wrappers applied to all response types.
- Why: Provide a human, supportive tone without introducing LLM risk or instability.
- How: Use fixed templates per response type (ANSWER, SLOT_REQUEST, SYSTEM_RESPONSE, REFUSAL, CLARIFY).
- When: Right before responses are returned to the UI (post-routing, pre-response).
- Where: To be implemented in `backend/rag/rag_service.py` (response formatting layer).
Future note: After stability gates and policy approval, this layer may be upgraded to LLM-based tone generation with strict guardrails and test coverage.

## Ambiguity Clarification Layer (Deterministic)
- What: A pre-routing clarification step for short or ambiguous queries (e.g., "order", "payment").
- Why: Prevent incorrect assumptions and improve user trust.
- How: Trigger on short inputs, generic keywords, or low confidence; return a fixed clarification menu.
- When: Before L1 retrieval (so we don't guess).
- Where: To be implemented in `backend/rag/rag_service.py` (or a pre-router helper).
Rule: If input is out-of-scope, refuse with a support path. If in-scope but unclear, clarify.
Future note: Clarification prompts can be LLM-generated later, but only with guardrails and regression tests.

## Transactional (L2) System Layer
- What: System handlers for actions like order status or complaints.
- Why: Deterministic, auditable actions separated from LLM logic.
- How: `route_system_intent()` maps internal intents to handlers.
- When: Only after CTA acceptance or slot completion.
- Where: `backend/systems/system_router.py`.

## Entities and Slot Handling
- What: Extract and validate entities like order_id and product_name.
- Why: Reduce invalid inputs and re-prompts.
- How: Regex extraction plus `slot_validations.json` rules.
- When: Every turn in L2 flow and CTA bridge.
- Where: `backend/rag/rag_service.py`, `backend/kb/slot_validations.json`.
Note: Slot filling is practically used for `order_id` and `product_name` only. `transaction_id` extraction exists in code but no intent requires it yet. Expansion to item/payment/transaction IDs should follow the taxonomy audit and slot contract updates.

## Guardrails
- What: Capability guard for refusal before LLM fallback.
- Why: Containment over helpfulness and reduced unsafe output.
- How: `capability_guard()` runs inside `l1_router.py` (pre-filter) and again in `rag_service.py` (post-L1, pre-LLM).
- When: Before retrieval and again after L1 fails (before LLM fallback).
- Where: `backend/rag/l1_router.py`, `backend/rag/capability_guard.py`.

## Session and Memory
- What: In-memory session state for multi-turn flows.
- Why: Support CTA and slot collection without full memory.
- How: `_SESSIONS` dict with turn counters and intent state.
- When: All user sessions.
- Where: `backend/rag/rag_service.py`.
Future note: A conversation engine can rehydrate memory using a stable user identifier (e.g., user_id or mobile). This requires explicit consent, privacy rules, and retention limits and will be defined in Phase 4.

## Evaluation and Validation
- What: Automated regression tests for L1 and L2.
- Why: Ensure deterministic behavior and prevent drift.
- How: `evaluation/run_evaluation.py` with strict and hybrid modes.
- When: Phase 2 and before releases.
- Where: `evaluation/`, `evaluation/test_cases_*`.

## Operations and Observability
- What: Logging, monitoring, privacy, and rollout control.
- Why: Production visibility and controlled risk.
- How: Minimal structured logging (PII-safe JSON) in `rag_service.py` before expansion, full observability in later phases.
- When: Phase 2.5 and Phase 8.
- Where: Roadmap sections and logging in `backend/`.
Note: L1-only goes live first. Async processing, shared sessions, queues, and autoscaling are Phase 7+ items.

## Fail-Safe Fallbacks (Debugging Note)
These are intentional safety fallbacks to avoid crashes. If behavior degrades, inspect logs and root causes.
1. L1 KB load fallback: if KB JSON fails to load, L1 returns no match.
2. L2 KB load fallback: if intent/slot/capability JSON fails to load, L2 refuses safely.
3. Embeddings load fallback: if embeddings fail to load, semantic retrieval is disabled.
4. System handler fallback: if a system handler raises or is not wired, respond with support contact.
5. API hard safety net: unexpected errors return a safe fallback message.

## Async Migration (When To Do It)
Remain synchronous until scale demands it. Move to async when:
1. Sustained concurrency causes queueing or timeouts.
2. p95 latency spikes on OpenAI/IO under moderate load.
3. You need more throughput per worker without scaling replicas.
Important: async only helps if downstream calls are async or offloaded.

## Deployment and Environment Control
- What: Environment flags for eval modes and feature gates.
- Why: Safe runtime toggles without code edits.
- How: Env vars plus planned L2 feature flag for production.
- When: Before deployment and during staged rollout.
- Where: `.env` locally, deployment environment variables in production.
Note: After L1-only launch, add rate limiting, queueing, and horizontal scaling before public scale-up.

## Frontend
- What: Web UI for user interaction.
- Why: Real user access and L1-only launch.
- How: Simple HTML UI with API calls.
- When: L1-only launch includes clear disclaimer.
- Where: `frontend/index.html`.

## Execution Flow (High Level)
- Step 1: Extract entities and load session state.
- Step 2: L1 retrieval (exact -> semantic -> alias).
- Step 3: If L1 is L2-capable, set CTA and await opt-in.
- Step 4: If CTA accepted or slots provided, execute L2.
- Step 5: If L1 fails, apply guardrails before LLM fallback.
- Step 6: Refuse safely if no safe path exists.

## Stability Gates (Phase Exit Criteria)
- No critical errors across 100 end-to-end test runs.
- 100% regression tests pass in EVAL_MODE=true (L1 and L2).
- No crashes with OpenAI unavailable (200 automated runs).
- L1 containment rate >= 95% on eval suite.
- LLM fallback rate <= 5% on eval suite.
- No session leakage across 50 simulated sessions.
- CTA success >= 95% for at least 3 key intents.

## L1-Only Launch Checklist
- Hard-disable L2 paths via feature flag.
- Suppress CTA when L2 is disabled.
- Minimal structured logging enabled.
- Safe fallback includes support contact.
- Production KB freeze documented and enforced.
- Frontend disclaimer for FAQ-only scope.
- Manual staged rollout before public launch.
