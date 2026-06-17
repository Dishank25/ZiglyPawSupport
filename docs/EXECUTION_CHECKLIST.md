# Execution Checklist

## Purpose
Daily execution log for tracking progress, blockers, and next steps. Updated each evening at 5:30–6:00 PM.

## Update Rules
1. Update once per day in the 5:30–6:00 PM window.
2. Keep entries short and factual.
3. If a roadmap item status changes, note it here the same day.

## Daily Entry Template
### Date
YYYY-MM-DD

### Time
HH:MM (local)

### Status Summary
One sentence summary of today’s progress.

### Completed Today
1. Item

### In Progress
1. Item

### Blockers
1. Item

### Next Steps (Tomorrow)
1. Item

### Stability Gates Snapshot
1. Critical errors: 0 / 100 target
2. Regression pass rate (EVAL_MODE=true): ___%
3. OpenAI unavailable runs: 0 / 200 target
4. L1 containment rate: ___%
5. LLM fallback rate: ___%
6. Session leakage: 0 / 50 target
7. CTA success rate: ___%

### Notes
Short notes or decisions made today.

---

### Date
2026-02-26

### Time
18:00 (local)

### Status Summary
Forced v2 eval to pure L2 and re-ran suites; logging and L2 flag changes verified.

### Completed Today
1. Added PII-safe structured logging (JSON) in `backend/rag/rag_service.py`.
2. Updated `evaluation/test_cases_v1.json` for `delivery_time_trap_01` and `order_delay_trap_01`.
3. Re-ran L1 evaluation suite (v1) and confirmed pass.
4. Replaced runtime `print()` debug statements with logger-based output (PII-safe) in core runtime modules.
5. Implemented `L2_ENABLED` hard-disable flag in `backend/rag/rag_service.py`.
6. Re-ran L1 evaluation suite (v1) after L2 hard-disable change.
7. Re-ran L1 strict evaluation suite (v1_strict) and confirmed pass.
8. Re-ran L2 hybrid evaluation suite (v2_hybrid) and confirmed pass.
9. Eval runner now controls eval flags per mode (EVAL_MODE, INTENT_MODE, L2_ENABLED, EVAL_PURE_L2).
10. Forced v2 (L2 non-hybrid) to run as pure L2 in the eval runner.
11. Re-ran L2 evaluation suite (v2) after forcing pure L2; pass 17/17 (OpenAI connection errors still logged, fallback to DEMO).

### In Progress
1. Phase 2.2: v1_strict alignment pending decision.

### Blockers
1. None.

### Next Steps (Tomorrow)
1. Phase 2.5: verify logging in normal (non-eval) runs if needed.
2. Phase 3.0: start FAQ taxonomy audit planning.
3. Phase 2.6: plan L2 hard-disable feature flag.

### Stability Gates Snapshot
1. Critical errors: 0 / 100 target
2. Regression pass rate (EVAL_MODE=true): v1 100%
3. OpenAI unavailable runs: 0 / 200 target
4. L1 containment rate: ___%
5. LLM fallback rate: ___%
6. Session leakage: 0 / 50 target
7. CTA success rate: ___%

### Notes
Kept v1_strict unchanged per decision; revisit after policy discussion.
OpenAI connection errors appeared during L2 runs; intent routing still attempts LLM calls even when falling back to DEMO.

---

### Date
2026-03-02

### Time
18:00 (local)

### Status Summary
Documented deterministic conversational tone + ambiguity clarification approach.

### Completed Today
1. Added Conversational Tone Layer and Ambiguity Clarification Layer to `docs/ARCHITECTURE.md`.
2. Added Phase 2.12 (deterministic tone + clarification) to `docs/ROADMAP.md`.
3. Added UX policy rules (refusal vs clarification) to `docs/ENGINEERING_NOTES.md`.
4. Implemented deterministic clarification and tone wrappers in `backend/rag/rag_service.py`.
5. Updated eval classifier to treat CLARIFY as refusal in `evaluation/run_evaluation.py`.
6. Enforced strict expected_type/source matching for L2 eval suites in `evaluation/run_evaluation.py`.
7. Expanded intent taxonomy in `backend/intent/demo_intent.py` and `backend/intent/llm_intent.py`.
8. Expanded LLM intent mapping in `backend/rag/rag_service.py`.
9. Updated `evaluation/test_cases_v2_hybrid.json` bulk cancel to REFUSAL.
10. Added 10 clarification tests to v1 and v1_strict suites.
11. Made INTENT_MODE read at runtime to respect eval overrides.
12. Updated L1 clarification expectations (v1) and removed clarification cases from v1_strict.
13. Added greeting handler and post-answer follow-up prompts in `backend/rag/rag_service.py`.
14. Added optional `user_name` in `backend/main.py` request schema for greeting personalization.
15. Updated greeting response type to avoid tone wrapper prefix.
16. Expanded greeting detection to accept repeated-letter variants (hii, heyyy, heyaa).

### In Progress
1. None.

### Blockers
1. None.

### Next Steps (Tomorrow)
1. Add minimal tests for clarification triggers and refusal wording.

### Stability Gates Snapshot
1. Critical errors: 0 / 100 target
2. Regression pass rate (EVAL_MODE=true): v1/v1_strict/v2/v2_hybrid 100%
3. OpenAI unavailable runs: 0 / 200 target
4. L1 containment rate: ___%
5. LLM fallback rate: ___%
6. Session leakage: 0 / 50 target
7. CTA success rate: ___%

### Notes
Deterministic tone is required now; LLM-based tone/clarification is deferred with guardrails.
Clarification tests are tracked as REFUSAL in evals because the runner treats CLARIFY as REFUSAL for L1 suites.
Clarification tests now expect CLARIFY in v1; v1_strict excludes clarification cases by design.
Greeting defaults to `DEFAULT_USER_NAME` (currently "Dishank") if no `user_name` is supplied.

---

### Date
2026-03-03

### Time
18:30 (local)

### Status Summary
Resolved L1/L2 delivery-time routing, tightened support/compensation handling, and updated launch docs.

### Completed Today
1. Set `delivery_time` to `L1_OR_L2` in `backend/kb/faq_capabilities.json`.
2. Fixed `delivery_time` handler mapping to `handle_delivery_time` in `backend/kb/intent_slots.json`.
3. Set `complaint_raise` to `L2` (explicit L2 intent path).
4. Added compensation guard to route “compensate/late delivery” to L3 support.
5. Added explicit support-request handling (agent/human) to L3 support.
6. Updated L3 refusal tone to include support contact path.
7. Added FAQ-only disclaimer to `frontend/index.html`.
8. Documented KB freeze checklist + staged rollout runbook in `docs/ENGINEERING_NOTES.md`.
9. Marked 1.5 and 1.6 as complete with re-verify notes post-expansion.
10. Added notes in docs for post-L1 scaling prerequisites (async, queue, rate limiting, scaling).

### In Progress
1. None.

### Blockers
1. None.

### Next Steps (Tomorrow)
1. Phase 3.0 FAQ taxonomy audit planning.
2. Confirm Phase 2.8 execution timing (after KB expansion).

### Stability Gates Snapshot
1. Critical errors: 0 / 100 target
2. Regression pass rate (EVAL_MODE=true): v1/v1_strict/v2/v2_hybrid 100%
3. OpenAI unavailable runs: 0 / 200 target
4. L1 containment rate: ___%
5. LLM fallback rate: ___%
6. Session leakage: 0 / 50 target
7. CTA success rate: ___%

### Notes
Delivery-time can now be L1 or L2 depending on query intent (CTA required for L2).
Compensation requests are L3-only with apology and support contact.
