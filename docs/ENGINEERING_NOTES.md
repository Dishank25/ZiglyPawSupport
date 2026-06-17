# Engineering Notes

## Purpose
Single source for fix status, deferred work, and JSON-related notes (JSON files cannot contain comments).

## Completed (Already in Code)
1. CTA appended in `backend/rag/rag_service.py` to keep KB answers clean.
2. LLM rephrase safety guard in `backend/rag/rag_answer.py` (fact-drift checks and EVAL_MODE bypass).
3. File-relative KB/data paths in `backend/rag/rag_service.py`, `backend/rag/l1_router.py`,
   and `backend/rag/retrieval.py`.
4. L1 router priority enforced: exact -> semantic -> alias.
5. System routing via explicit handler registry in `backend/systems/system_router.py`.
6. Temporary L2 downgrades in `backend/kb/faq_capabilities.json` for:
   `order_delay`, `return_process`, `payment_success_not_confirmed`, `payment_failed_deducted`.
7. L1 -> L2 entity persistence using `l1_entities` buffer (prevents re-prompt after CTA).
8. LLM intent fallback to DEMO on error with logging (prevents crashes/refusal spikes).
9. OpenAI embeddings error handling in `backend/rag/retrieval.py` (safe skip on failure).
10. `backend/rag/test_chunking.py` uses absolute import for reliable execution.
11. Minimal structured logging (PII-safe JSON) in `backend/rag/rag_service.py`.
    - Note: Logs exist but are not visible unless a log sink/viewer is configured (Phase 2.5).
12. Eval v1 traps aligned with policy for `delivery_time_trap_01` and `order_delay_trap_01`.
13. Replaced runtime `print()` debug statements with logger-based output (PII-safe) in core runtime modules.
14. L2 hard-disable feature flag implemented in `backend/rag/rag_service.py` (`L2_ENABLED`).
15. Evaluation runner now sets eval flags per mode (EVAL_MODE, INTENT_MODE, L2_ENABLED, EVAL_PURE_L2) to avoid .env dependence.
16. Evaluation runner forces pure L2 for `test_cases_v2.json` (mode `l2` non-hybrid).
17. Deterministic conversational tone + ambiguity clarification implemented (Phase 2.12).
18. Eval runner now enforces expected_type/source for L2 suites and CLARIFY is treated explicitly.
19. Intent taxonomy expanded for return/refund/payment/delivery/inventory in intent classifiers and LLM intent map.
20. Intent router now reads INTENT_MODE at runtime (eval overrides honored).
21. Demo intent now includes order cancellation and cancel-after-ship routing for policy-aligned L2/L3 behavior.
22. Greeting handler and post-answer follow-up prompts added (deterministic conversational UX).
23. Greeting response type separated from ANSWER to avoid tone wrapper prefix.
24. Greeting detection now tolerates repeated-letter variants (hii, heyyy, heyaa).
25. Safe fallback message updated to include a support contact path (L1-only launch).
26. Frontend disclaimer added for FAQ-only scope (L1-only launch).
27. Support-request keywords (agent/human) now route to L3 refusal with support contact.
28. Delivery-time handler mapping fixed (delivery_time -> handle_delivery_time).
29. Intent/slot taxonomy alignment for L2 intents (complaint_raise now L2; delivery_time set to L1_OR_L2).
30. Note: Re-verify 1.5 and 1.6 after KB expansion batches in case policy/taxonomy changes.

## Active Fixes (Not Deferred)
1. Eval-guardrail alignment (Phase 2.2) — v1 aligned; v1_strict pending decision.
2. FAQ taxonomy audit for KB expansion (Phase 3.0) — classify L1/L2/L3, slot needs, overlaps.
3. L1-only launch: production KB freeze process (Phase 2.8).
4. L1-only launch: manual staged rollout (Phase 2.10).
5. L1-only launch: shadow testing (Phase 2.11, optional before L2/memory).
6. Post L1-live scaling prerequisites (Phase 7+): async handling, shared sessions, queue, rate limiting, and horizontal scaling.

## Deferred Fixes (By Decision)
1. Optional: Unicode punctuation normalization (valid UTF-8; no mojibake). Keep as-is unless ASCII-only UI required.
2. Embeddings/KB versioning or regeneration workflow (defer until FAQ expansion is finalized).
3. Embedding load performance (cache).
4. In-memory session TTL/Redis (defer until later phase).
5. Strict JSON LLM intent prompt (OUT_OF_SCOPE on ambiguity/multi-intent):
   - Defer until Phase 5+ after policy and eval alignment.
   - Requires updating eval suites and clarifying interaction with deterministic clarification flow.

## Phase 2 Exit Criteria (Measured)
Prerequisite: Complete Phase 2.2 (eval-guardrail alignment) before using these metrics.
1. 0 critical errors across 100 end-to-end test runs.
2. 100% regression tests pass in EVAL_MODE=true (L1 and L2).
3. 0 crashes/500s across 200 automated runs with OpenAI unavailable (graceful fallback only).
4. L1 deterministic containment rate >= 95% on the eval suite.
5. LLM fallback rate <= 5% during the eval suite.
6. 0 session leakage across 50 simulated sessions.
7. CTA flow success >= 95% for at least 3 key intents.

## KB Expansion Notes
1. Planned expansion size: ~219 FAQs across ~15 categories and ~80 sub-categories.
2. Add FAQ taxonomy audit before expansion (classify L1/L2/L3, slot needs, overlaps).
3. Expand in batches of 20-30 FAQs; re-run evals after each batch.
4. Run alias collision checks and freeze embedding model per batch.
5. Add minimal structured logging before expansion (turn_id, l1_faq_key, l1_score, intent, response_type).
6. Slot filling is practically used for `order_id` and `product_name` only. `transaction_id` extraction exists but no intent currently requires it.
7. During batch expansion, run taxonomy audit in parallel for each batch; expand slot filling (item/payment/transaction IDs) only where the taxonomy requires it.

## Production KB Lock (Process)
This is a deployment discipline requirement for L1-only launch.
Why it matters: KB freeze protects the content accuracy and reproducibility.
Status: Define now; execute after KB expansion is finalized.
1. Snapshot and record hashes for:
   - `backend/kb/canonical_faqs.json`
   - `backend/kb/faq_aliases.json`
   - `backend/kb/faq_capabilities.json`
   - `backend/data/faq_embeddings.json`
2. Store hashes in a release note or tag for that deploy.
3. Rule: No KB edits on the production branch without a new deploy.
4. All KB edits happen on dev/staging only; prod requires a new snapshot.

## KB Freeze Checklist (Execution)
Run this after KB expansion is finalized and before L1-only go-live.
1. Confirm expansion is complete and approved (no pending KB edits).
2. Generate hashes for the frozen KB files.
3. Store the hash list in the release notes for the deploy.
4. Tag the release as `kb-freeze-vX.Y` in your versioning system.
5. Lock the production branch from KB edits until the next release.
6. Deploy the frozen build and verify hashes match the recorded list.
Command (PowerShell) to generate hashes:
```powershell
Get-FileHash backend/kb/canonical_faqs.json,
             backend/kb/faq_aliases.json,
             backend/kb/faq_capabilities.json,
             backend/data/faq_embeddings.json |
Format-Table -AutoSize
```

## Staged Rollout Runbook (Execution)
Run this after KB freeze and L1-only launch readiness.
1. Set production flags for L1-only mode (L2 disabled, CTA suppressed).
2. Share the staging URL with 5-10 internal users only.
3. Observe logs for 24-48 hours.
4. If stable, expand to a larger internal cohort.
5. If still stable, publish publicly with a rollback plan ready.
Suggested go/no-go checks:
1. No critical errors during the pilot.
2. No unexpected refusal spikes.
3. No incorrect FAQ matches reported by internal users.
4. L1 answers remain within expected policy boundaries.
Rollback triggers:
1. Error rate spikes above baseline.
2. Repeated wrong FAQ matches in the same category.
3. User complaints or support tickets linked to the bot increase sharply.

## UX Policy Notes
1. Out-of-scope queries must refuse and provide a support path (do not ask for more info).
2. In-scope but ambiguous queries should trigger a clarification menu (do not guess an intent).
3. Conversational tone should be deterministic templates per response type in Phase 2.12.
4. LLM-based tone/clarification is deferred and must be guarded and regression-tested before enablement.
5. Compensation requests for late delivery are L3 only: apologize and direct to support (emotion-aware tone will be added later).

## Switch Behavior Reference (Recap)
This section documents how runtime switches affect UI and evaluation. These flags are global runtime switches, not evaluation-only.

### Defaults (if not set)
1. `INTENT_MODE` defaults to `LLM`.
2. `L2_ENABLED` defaults to `false`.
3. `EVAL_MODE` defaults to `false`.
4. `EVAL_PURE_L2` defaults to `false`.

### Core Effects (Single Switch)
1. `EVAL_MODE=true`: disables OpenAI embeddings and LLM rephrase. L1 retrieval becomes exact+alias only. LLM intent is still controlled by `INTENT_MODE`.
2. `EVAL_PURE_L2=true`: bypasses L1 router and forces L2 flow on (overrides `L2_ENABLED`).
3. `L2_ENABLED=true`: CTA and L2 slot flow are allowed.
4. `L2_ENABLED=false`: CTA suppressed and L2 flow blocked after L1 miss.
5. `INTENT_MODE=LLM`: use LLM intent (falls back to DEMO if API fails).
6. `INTENT_MODE=DEMO`: use rules-based intent only.

### Common Combinations (Behavior Summary)
1. UI default: `EVAL_MODE=false`, `EVAL_PURE_L2=false`, `L2_ENABLED=true`  
Result: Full L1 + CTA + L2 flow, embeddings and LLM rephrase enabled.
2. L1-only UI: `EVAL_MODE=false`, `EVAL_PURE_L2=false`, `L2_ENABLED=false`  
Result: L1 answers only; no CTA; no L2.
3. L1 eval: `EVAL_MODE=true`, `EVAL_PURE_L2=false`, `L2_ENABLED=false`  
Result: Deterministic L1 eval; embeddings and rephrase off; no L2.
4. L2 eval (pure): `EVAL_MODE=true`, `EVAL_PURE_L2=true`  
Result: L1 bypassed; L2 slot flow forced; safe for L2 tests.
5. Mixed / risky: `EVAL_MODE=true` and `EVAL_PURE_L2=true` in UI  
Result: UI runs in evaluation mode; L2 forced on; not representative of production.

### OpenAI Key Removed
1. If `EVAL_MODE=false` and `OPENAI_API_KEY` is missing, embeddings and LLM rephrase will fail and degrade to safe fallbacks.
2. If `INTENT_MODE=LLM` and key is missing, intent will fall back to DEMO.

### Recommended Practice (Industry Standard)
1. Keep `EVAL_MODE` and `EVAL_PURE_L2` out of `.env` for normal UI runs.
2. Set eval flags only in the test command environment.
3. Prefer the evaluation runner defaults; it now sets flags per mode, so .env values are ignored during evals.

### Evaluation Runner Overrides (run_evaluation.py)
1. Always sets `EVAL_MODE=true` and `INTENT_MODE=DEMO` during eval runs.
2. For `--mode l1`: sets `L2_ENABLED=false` and `EVAL_PURE_L2=false` (pure L1).
3. For `--mode l2` (non-hybrid/v2): forces `EVAL_PURE_L2=true` so L1 answers are never allowed.
4. For `--mode l2 --hybrid`: sets `L2_ENABLED=true` and `EVAL_PURE_L2=false` (hybrid L1+L2).

## JSON Notes (Cannot Comment In-File)
1. `backend/kb/intent_slots.json`
   - Intent routing aligned with slots as of current taxonomy; re-verify after KB expansion.
2. `backend/kb/canonical_faqs.json`
   - No entries for `return_request`, `refund_status`, `payment_status` (intentional L2-only until FAQ expansion).
3. `backend/kb/faq_capabilities.json`
   - Temporary L2 downgrades listed in "Completed" section.

## Fail-Safe Fallbacks (Debugging Note)
These are intentional safety fallbacks to avoid crashes. If you observe degraded behavior, check logs and root causes rather than assuming the system is healthy.
1. L1 KB load fallback in `backend/rag/l1_router.py`:
   - If KB JSON fails to load, L1 returns no match (so it may look like "no answer" even when the KB is missing or malformed).
2. L2 KB load fallback in `backend/rag/rag_service.py`:
   - If `intent_slots.json`, `slot_validations.json`, or `faq_capabilities.json` fails to load, L2 will refuse safely and the service still starts.
3. Embeddings load fallback in `backend/rag/retrieval.py`:
   - If `backend/data/faq_embeddings.json` fails to load, semantic retrieval is disabled (empty candidate list).
4. System handler fallback in `backend/systems/system_router.py`:
   - If a system handler raises (or mocks are disabled without real clients), the response is a safe "contact support" message.
5. API hard safety net in `backend/main.py`:
   - If any unexpected exception escapes the pipeline, the API returns a safe fallback message and logs the exception.

## Async Migration (When To Do It)
Stay synchronous until scale or latency makes it necessary. Move to async when any of these are true:
1. Sustained concurrency causes visible queueing or timeouts in staging.
2. p95 latency spikes during OpenAI/IO calls under moderate load.
3. You need higher throughput per worker without adding more replicas.
When you migrate, ensure downstream calls are truly async or moved to thread executors; otherwise async endpoints won’t help.
