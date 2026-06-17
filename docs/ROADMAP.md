# Project Roadmap (Detailed, Sequenced + Status)

Legend:
- ✅ Done
- ⏳ Planned
- ⏸️ Deferred

Notes:
- Subtasks are listed as `X.Y` and `X.Y.Z` using single-level list items to avoid nested lists.
- Each task includes complexity, current issues (pre-fix), post-fix risks, post-fix benefits, and a recommendation.

## Stability Gates (Must Pass Before Moving Phases)
1. 0 critical errors across 100 end-to-end test runs.
2. 100% regression tests pass in EVAL_MODE=true (L1 and L2).
3. 0 crashes/500s across 200 automated runs with OpenAI unavailable (graceful fallback only).
4. L1 deterministic containment rate >= 95% on the eval suite.
5. LLM fallback rate <= 5% during the eval suite.
6. 0 session leakage across 50 simulated sessions.
7. CTA flow success >= 95% for at least 3 key intents.

## L1-Only Launch Checklist (Before Real Website)
1. Hard-disable all L2 paths via feature flag (default OFF in production).
2. Suppress CTA when L2 is disabled (no dead "yes" path).
3. Minimal structured logging enabled (turn_id, l1_faq_key, l1_score, intent, response_type).
4. Safe fallback message includes support contact.
5. Production KB freeze process documented and enforced.
6. Frontend disclaimer visible: FAQ-only scope.
7. Manual staged rollout (internal users first, then expand).

## Fail-Safe Fallbacks (Debugging Note)
These are intentional safety fallbacks to avoid crashes. If behavior degrades, inspect logs and root causes.
1. L1 KB load fallback: if KB JSON fails to load, L1 returns no match.
2. L2 KB load fallback: if intent/slot/capability JSON fails to load, L2 refuses safely.
3. Embeddings load fallback: if embeddings fail to load, semantic retrieval is disabled.
4. System handler fallback: if a system handler raises or is not wired, respond with support contact.
5. API hard safety net: unexpected errors return a safe fallback message.

## Async Migration (When To Do It)
Stay synchronous until scale demands it. Move to async when:
1. Sustained concurrency causes queueing or timeouts.
2. p95 latency spikes on OpenAI/IO under moderate load.
3. You need more throughput per worker without scaling replicas.
Note: async only helps if downstream calls are async or offloaded.

## Capability Levels (Internal Milestones)
1. Current: Level 3 - Deterministic Containment RAG (Exact -> Semantic -> Alias, LLM rephrase/fallback only).
2. Next: Level 3.5 - ANN-Backed Hybrid RAG (Qdrant/Pinecone) [Phase 3.4].
3. Then: Level 4 - Context-Aware Memory RAG (history-conditioned retrieval) [Phase 4].
4. Later: Level 5 - Controlled Agentic RAG (LLM planner + tool gating) [Phase 6+].

## Industry Gaps (Phase Mapping)
1. No safe fallback when external services fail beyond basic error handling. (Phase 7.3)
2. No consistent retry/backoff policy across clients. (Phase 7.3)
3. No clear rules on what user data can be stored or logged, or for how long. (Phase 8.1)
4. Secrets are stored only in env vars; no managed secrets store. (Phase 10.2)
5. Logs are not structured for analytics or KPI tracking. (Phase 8.2)
6. No dashboards for accuracy, errors, or latency trends. (Phase 8.5)
7. Tests do not fully align with policy/guardrails, so results can be misleading. (Phase 2.2)
8. No gold set to measure semantic retrieval accuracy. (Phase 2.4)
9. Embeddings reload per request, wasting CPU and slowing responses. (Phase 7.1)
10. No KB/embedding versioning; changes can silently desync retrieval. (Phase 3.2)
11. No real conversation memory; context is lost across turns. (Phase 4)
12. No human handoff workflow for real escalation. (Phase 6.4)
13. No real complaint/ticketing integration. (Phase 6.1)
14. No load testing to prove scalability. (Phase 10.3)
15. No staged rollout or rollback plan to reduce release risk. (Phase 9.3)

## Dev Phase vs Production Phase (How To Apply Precautions)
1. Dev phase (add now): Use local or staging data only; keep debug logs; use basic timeouts; run manual regression checks on CTA/L2/fallback; keep a simple rollback path.
2. Production phase (add before go-live): Use structured logs + redaction + retention policy; monitoring/alerts for error rate, fallback rate, and latency; secrets manager + least privilege; load testing; staged rollouts with rollback.

## Completed Work - Future Additions (From Current Fixes)
1. Add unit tests for entity merge and CTA acceptance.
2. Track LLM fallback rate and alert on spikes.
3. Alert on embedding failure rate and timeouts.
4. Add CI smoke checks for `backend/rag/test_chunking.py`.
5. Ensure eval scripts always run with UTF-8 output settings.

## Phase 0 - Execution Contract (Approved)
1. ✅ 0.1 Define architecture: L1 FAQ -> CTA -> L2 -> LLM fallback  
Complexity: Low  
Risk: Low  
Current issues: None observed (contract approved).  
Post-fix risks: Low; risk of drift if changes bypass the contract.  
Post-fix benefits: Clear ownership boundaries; faster debugging and safer changes.  
Recommendation: Keep contract in docs and require explicit approval for any change.  
Precautions (Dev) [Done]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Require sign-off, record decisions, and gate changes via review.  

2. ✅ 0.2 Freeze layer responsibilities  
Complexity: Low  
Risk: Low  
Current issues: None observed.  
Post-fix risks: Low; risk of silent drift if edits are made without review.  
Post-fix benefits: Prevents accidental re-architecture and regressions.  
Recommendation: Add a lightweight review checklist for any cross-layer change.  
Precautions (Dev) [Done]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Use change control and review checklist for cross-layer edits.  

3. ✅ 0.3 Document in `docs/ENGINEERING_NOTES.md`  
Complexity: Low  
Risk: Low  
Current issues: Doc drift can occur if not updated.  
Post-fix risks: Low; requires discipline to keep docs in sync.  
Post-fix benefits: Single source of truth for scope and decisions.  
Recommendation: Update notes alongside every code change that affects behavior.  
Precautions (Dev) [Done]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Update docs with code changes and maintain a changelog.  

## Phase 1 - Stabilization (Core Fixes)
1. ✅ 1.1 L1 -> L2 entity persistence (CTA flow)  
Complexity: Medium  
Risk: Low-Medium  
Current issues: Prior behavior re-prompted users for known slots.  
Post-fix risks: Low-Medium; incorrect state merge could carry stale entities.  
Post-fix benefits: Fewer redundant prompts and faster task completion.  
Recommendation: Add unit tests for entity merge and CTA acceptance.  
Precautions (Dev) [Done]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Add unit tests for merge logic and clear state on session end.  

2. ✅ 1.2 LLM intent fallback to DEMO on error  
Complexity: Low  
Risk: Low  
Current issues: LLM failures previously caused refusals or errors.  
Post-fix risks: Low; confidence scores may differ between LLM and DEMO.  
Post-fix benefits: Improved reliability when OpenAI is down.  
Recommendation: Log fallback rate to monitor LLM stability.  
Precautions (Dev) [Done]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Monitor fallback rate and alert on spikes; keep fail-safe on.  

3. ✅ 1.3 Embeddings error handling in retrieval  
Complexity: Low  
Risk: Low  
Current issues: OpenAI failures could crash requests.  
Post-fix risks: Low; semantic retrieval degrades silently unless monitored.  
Post-fix benefits: No request crashes; graceful degradation.  
Recommendation: Add alerting on embedding failure rate.  
Precautions (Dev) [Done]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Set OpenAI timeouts and alert on failure rate.  

4. ✅ 1.4 Absolute import for `backend/rag/test_chunking.py`  
Complexity: Low  
Risk: Low  
Current issues: Relative import failed when run from repo root.  
Post-fix risks: Low; none expected.  
Post-fix benefits: Consistent script execution.  
Recommendation: Run this in CI smoke checks.  
Precautions (Dev) [Done]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Run in CI smoke checks and keep repo root PYTHONPATH consistent.  

5. ✅ 1.5 Delivery-time handler mismatch  
Complexity: Low  
Risk: Low  
Current issues: None (handler mapping fixed).  
Post-fix risks: Low; localized mapping change.  
Post-fix benefits: Correct delivery-time answers.  
Recommendation: Fix when policy decisions are unfrozen.  
Note: If delivery-time policy changes during KB expansion, re-verify handler mapping.  
Precautions (Dev) [Done]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Use staging, tests, monitoring, and rollback plans before rollout.  

6. ✅ 1.6 Unreachable L2 intents / taxonomy drift  
Complexity: High  
Risk: High  
Current issues: None (intent routing and slot configs aligned).  
Post-fix risks: High; expanding taxonomy can introduce routing regressions.  
Post-fix benefits: Full transactional coverage.  
Recommendation: Redesign taxonomy only after intent audit.  
Note: Re-validate intent reachability after KB expansion batches.  
Precautions (Dev) [Done]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Audit intent coverage and roll out changes incrementally.  

## Phase 2 - Validation & Evaluation
1. ✅ 2.1 Run evaluation suites (EVAL_MODE=true)  
Complexity: Low  
Risk: Low  
Current issues: Windows console encoding can fail without UTF-8.  
Post-fix risks: Low; ensure PYTHONIOENCODING is set.  
Post-fix benefits: Baseline regression checks are available.  
Recommendation: Keep UTF-8 env vars in dev scripts. Use the evaluation runner defaults (it sets EVAL_MODE, INTENT_MODE, and L2 flags per mode).  
Note: v2 (L2 non-hybrid) now runs as pure L2 by default to prevent L1 answers from passing.
Precautions (Dev) [Done]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Isolate eval env and avoid production keys; force UTF-8 output.  

2. ⏳ 2.2 Align test cases with guardrails/policy  
Complexity: Medium  
Risk: Low-Medium  
Current issues: Test expectations conflict with current policy.  
Post-fix risks: Low-Medium; edits may reduce coverage or allow unsafe answers.  
Post-fix benefits: Tests measure the right behavior.  
Recommendation: Lock policy wording before editing tests.  
Precautions (Dev) [Planned]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Lock policy wording and keep a gold set for regression.  

3. ⏳ 2.3 Add tests for CTA decline + slot errors  
Complexity: Medium  
Risk: Low-Medium  
Current issues: Missing test coverage for negative confirmations.  
Post-fix risks: Low; tests may surface new edge cases.  
Post-fix benefits: Higher confidence in multi-turn flows.  
Recommendation: Add at least 3 CTA decline cases per intent family.  
Precautions (Dev) [Planned]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Reset session state between cases; validate multi-turn transitions.  

4. ⏳ 2.4 Add semantic retrieval accuracy tests (post-vector DB)  
Complexity: Medium  
Risk: Medium  
Current issues: No accuracy baselines for semantic retrieval.  
Post-fix risks: Medium; tuning thresholds may affect precision/recall.  
Post-fix benefits: Quantified retrieval quality.  
Recommendation: Create a small gold set (30-50 queries) first.  
Precautions (Dev) [Planned]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Freeze embedding model/version during evaluation.  

5. ✅ 2.5 Minimal structured logging (pre-expansion visibility)  
Complexity: Low  
Risk: Low-Medium  
Current issues: Limited visibility into retrieval and routing decisions during expansion.  
Note: Logs exist but are not visible unless a log sink/viewer is configured (Phase 2.5).  
Post-fix risks: Low; logging must avoid PII and excessive volume.  
Post-fix benefits: Traceability of L1 matches and intent routing at scale.  
Recommendation: Log only turn_id, l1_faq_key, l1_score, intent, response_type (no PII).  
Precautions (Dev) [Planned]: Keep logs local; avoid PII; sample if noisy.  
Precautions (Prod) [Planned]: Redact identifiers, retain short, and monitor volume.  

6. ✅ 2.6 L1-only launch hard-disable for L2 (feature flag)  
Complexity: Low  
Risk: Low  
Current issues: L2 paths are still reachable; mock responses could surface in production.  
Post-fix risks: Low; ensure default is OFF in production.  
Post-fix benefits: Prevents any transactional flow in L1-only launch.  
Recommendation: Gate L2 entry points and CTA bridge behind L2_ENABLED=false by default.  
Precautions (Dev) [Planned]: Test with L2_ENABLED=true/false.  
Precautions (Prod) [Planned]: Default OFF; block L2 in prod branch.  

7. ✅ 2.7 L1-only safe fallback message + support contact  
Complexity: Low  
Risk: Low  
Current issues: Generic refusal lacks a support path.  
Post-fix risks: Low.  
Post-fix benefits: Users are directed to the correct help channel.  
Recommendation: Update fallback text with support contact details.  
Precautions (Dev) [Planned]: Use placeholder contact until final info is approved.  
Precautions (Prod) [Planned]: Verify contact channel and wording.  

8. ⏳ 2.8 Production KB freeze process (version lock)  
Complexity: Low-Medium  
Risk: Low  
Current issues: KB files can change without tracking.  
Post-fix risks: Low; requires process discipline.  
Post-fix benefits: Reproducible production behavior.  
Recommendation: Snapshot KB + embeddings, record hashes, and forbid edits on prod branch.  
Note: Process is documented in `docs/ENGINEERING_NOTES.md` but must be executed before launch.  
Precautions (Dev) [Planned]: Use a checklist before deploy.  
Precautions (Prod) [Planned]: Lock prod KB and require new deploy for changes.  

9. ✅ 2.9 Frontend disclaimer for L1-only scope  
Complexity: Low  
Risk: Low  
Current issues: Users are not told scope limits.  
Post-fix risks: Low.  
Post-fix benefits: Reduced confusion and misrouted requests.  
Recommendation: Add a banner/footer: "FAQ answers only; for order/account help contact support."  
Precautions (Dev) [Planned]: Review wording with stakeholders.  
Precautions (Prod) [Planned]: Ensure visibility on all entry points.  

10. ⏳ 2.10 Manual staged rollout (internal pilot)  
Complexity: Low-Medium  
Risk: Low-Medium  
Current issues: No staged rollout process.  
Post-fix risks: Low?Medium; requires monitoring.  
Post-fix benefits: Catch issues before public launch.  
Recommendation: Start with internal users for 24-48 hours, then expand.  
Why it matters: Staged rollout protects the user experience and system stability.  
Status: Define now; execute after KB expansion and L1-only launch readiness.  
Steps:  
1. Share the staging URL with 5-10 internal users only.  
2. Monitor structured logs for refusals, fallback spikes, and wrong FAQ matches.  
3. If stable after 24-48 hours, expand to a larger internal group.  
4. Only then publish publicly and keep a rollback path ready.  
Precautions (Dev) [Planned]: Collect feedback and error logs.  
Precautions (Prod) [Planned]: Define rollback triggers.  

11. ⏳ 2.11 Shadow testing (optional before L2/memory)  
Complexity: Medium  
Risk: Medium  
Current issues: No silent comparison of new behavior.  
Post-fix risks: Medium; adds log volume.  
Post-fix benefits: Safer rollout of L2 and memory features.  
Recommendation: Generate shadow responses and compare offline before enabling.  
Precautions (Dev) [Planned]: Sample traffic only.  
Precautions (Prod) [Planned]: Ensure PII-safe logs.  

12. ✅ 2.12 Deterministic conversational tone + ambiguity clarification  
Complexity: Medium  
Risk: Low-Medium  
Current issues: Short/ambiguous queries (e.g., "order") can be misrouted; tone feels robotic.  
Post-fix risks: Low-Medium; poor templates can feel repetitive or overly verbose.  
Post-fix benefits: Clear, human-friendly UX without LLM risk; fewer wrong answers from ambiguity.  
Recommendation: Add fixed templates per response type and a fixed clarification menu for ambiguous inputs.  
Precautions (Dev) [Planned]: Keep templates short; validate against test cases.  
Precautions (Prod) [Planned]: Monitor clarification frequency and adjust menus based on analytics.  

## Phase 3 - Knowledge Expansion
Note: Planned expansion is ~219 FAQs across ~15 categories and ~80 sub-categories; expand in batches to control collisions.
1. ⏳ 3.0 FAQ taxonomy audit (pre-expansion classification)  
Complexity: Medium  
Risk: Low-Medium  
Current issues: Expansion lacks classification of L1/L2/L3 and slot needs.  
Post-fix risks: Low; requires upfront review time.  
Post-fix benefits: Prevents silent collisions and routing drift during expansion.  
Recommendation: Classify each FAQ as L1/L2/L3, identify slot needs (order_id/product_name/transaction_id/etc.), and detect overlaps before adding.  
Precautions (Dev) [Planned]: Use spreadsheet-only review; no code changes until approved.  
Precautions (Prod) [Planned]: Freeze taxonomy decisions per batch; document changes.  
Note: During batch expansion, run taxonomy audit in parallel for each batch so slot filling can be expanded safely where needed.  

2. ⏳ 3.1 Expand FAQs + aliases  
Complexity: Medium  
Risk: Low-Medium  
Current issues: Limited coverage and alias breadth.  
Post-fix risks: Low-Medium; added aliases may increase ambiguity.  
Post-fix benefits: Improved coverage and containment.  
Recommendation: Add FAQs in batches of 20-30 and re-eval after each batch; run alias collision checks.  
Precautions (Dev) [Planned]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Add in batches; run alias collision checks; version KB; freeze embedding model per batch.  

3. ⏸️ 3.2 Embeddings/KB versioning workflow (after FAQ expansion)  
Complexity: Medium  
Risk: Low-Medium  
Current issues: Embeddings can drift after KB edits.  
Post-fix risks: Low-Medium; process changes require team compliance.  
Post-fix benefits: Prevents stale semantic retrieval.  
Recommendation: Add hash/version to embedding outputs.  
Precautions (Dev) [Deferred]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Deferred]: Store hashes and block deploy on mismatch.  

4. ⏳ 3.3 Regenerate embeddings after expansion  
Complexity: Medium  
Risk: Low-Medium  
Current issues: New FAQs will not be semantically retrievable.  
Post-fix risks: Low-Medium; embedding model changes can alter ranking.  
Post-fix benefits: Accurate semantic recall after expansion.  
Recommendation: Pin embedding model version and record it.  
Precautions (Dev) [Planned]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Pin embedding model and verify retrieval on a gold set.  

5. ⏳ 3.4 Vector DB migration (Qdrant)  
Complexity: High  
Risk: Medium-High  
Current issues: Local JSON retrieval is not scalable.  
Post-fix risks: Medium-High; schema and latency tuning required.  
Post-fix benefits: Scalable, fast retrieval with proper indexing.  
Recommendation: Start with a small Qdrant prototype before full cutover.  
Precautions (Dev) [Planned]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Run shadow reads and dual-write before cutover.  

## Phase 4 - Conversation Engine (After Knowledge Expansion)
1. ⏳ 4.1 Define memory policy (what to store, TTL, sensitive data rules)  
Complexity: Medium  
Risk: Medium  
Current issues: Session memory is shallow (only slot state).  
Post-fix risks: Medium; storing too much context can increase costs and risk PII exposure.  
Post-fix benefits: Multi-turn continuity with controlled memory.  
Recommendation: Store only user-provided facts and slot history, not raw transcripts. Include a plan for identity-based memory rehydration (user_id/mobile) with explicit consent, privacy rules, and retention limits.  
Precautions (Dev) [Planned]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Apply PII rules, TTLs, and explicit opt-out policy.  

2. ⏳ 4.2 Implement conversation memory store (session history + summaries)  
Complexity: Medium-High  
Risk: Medium  
Current issues: No durable conversation memory across turns.  
Post-fix risks: Medium; memory corruption or leakage across sessions.  
Post-fix benefits: Better multi-turn coherence and follow-ups.  
Recommendation: Add per-session memory isolation and size limits.  
Precautions (Dev) [Planned]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Enforce per-session isolation and size limits; encrypt at rest.  

3. ⏳ 4.3 Context window management (summarization/compaction)  
Complexity: Medium  
Risk: Medium  
Current issues: Long chats have no compaction strategy.  
Post-fix risks: Medium; bad summaries can drop critical facts.  
Post-fix benefits: Stable latency and cost for long chats.  
Recommendation: Use deterministic summaries with validation tests.  
Precautions (Dev) [Planned]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Validate summaries and keep critical facts in structured memory.  

4. ⏳ 4.4 Conversation regression tests  
Complexity: Medium  
Risk: Low-Medium  
Current issues: No automated tests for multi-turn memory.  
Post-fix risks: Low; tests may reveal inconsistencies.  
Post-fix benefits: Confidence in memory behavior.  
Recommendation: Add 10-15 multi-turn scenarios with expected state.  
Precautions (Dev) [Planned]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Add deterministic fixtures and reset session between runs.  

## Phase 5 - Input Processing Enhancements
1. ⏳ 5.1 Multi-intent detection (ICM pre-filter)  
Complexity: Medium  
Risk: Medium  
Current issues: Multi-intent queries may be routed to a single FAQ incorrectly.  
Post-fix risks: Medium; false positives could over-refuse.  
Post-fix benefits: Cleaner routing and fewer incorrect answers.  
Recommendation: Start with simple rule-based detection, then evaluate LLM classification.  
Precautions (Dev) [Planned]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Use staging, tests, monitoring, and rollback plans before rollout.  

2. ⏳ 5.2 Emotion detection (EDM / tone adaptation)  
Complexity: Medium-High  
Risk: Medium  
Current issues: Responses may sound flat for frustrated users.  
Post-fix risks: Medium; misclassification can lead to inappropriate tone.  
Post-fix benefits: Higher user satisfaction in sensitive cases.  
Recommendation: Keep tone adaptation small and controlled (e.g., empathetic templates).  
Note: Deterministic tone templates are added earlier in Phase 2.12; LLM-based tone generation is a later upgrade with guardrails.  
Precautions (Dev) [Planned]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Use staging, tests, monitoring, and rollback plans before rollout.  

3. ⏳ 5.3 Strict JSON LLM intent prompt (OUT_OF_SCOPE on ambiguity/multi-intent)  
Complexity: Medium  
Risk: Medium  
Current issues: Current LLM intent can accept ambiguous queries; behavior is not strictly JSON-only.  
Post-fix risks: Higher refusal rate; conflicts with clarification flow if not aligned.  
Post-fix benefits: More deterministic and testable LLM intent outputs.  
Recommendation: Add after Phase 2.2 policy alignment; update eval suites and clarify precedence with clarification.  
Precautions (Dev) [Planned]: Run side-by-side logging to compare refusal rates.  
Precautions (Prod) [Planned]: Gradual rollout with monitoring and rollback.  

## Phase 6 - Integrations
1. ⏳ 6.1 CRM API integration (ticketing + escalation)  
Complexity: High  
Risk: Medium-High  
Current issues: No real ticket creation or escalation.  
Post-fix risks: Medium-High; auth/latency failures can degrade UX.  
Post-fix benefits: Real escalation workflow and reduced manual effort.  
Recommendation: Build read-only endpoints first, then enable writes.  
Precautions (Dev) [Planned]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Use sandbox credentials, rate limits, and circuit breakers.  

2. ⏳ 6.2 OMS/WMS/POS real APIs  
Complexity: High  
Risk: Medium-High  
Current issues: Mock data only.  
Post-fix risks: Medium-High; external dependency failures need robust handling.  
Post-fix benefits: Real transactional accuracy.  
Recommendation: Add circuit-breaker logic for each system.  
Precautions (Dev) [Planned]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Use sandbox and timeouts; handle partial failures gracefully.  

3. ⏳ 6.3 Shopify storefront integration  
Complexity: Medium  
Risk: Medium  
Current issues: No storefront deployment.  
Post-fix risks: Medium; session mismatch and CORS issues possible.  
Post-fix benefits: Live customer support on storefront.  
Recommendation: Use a staging store for integration tests.  
Precautions (Dev) [Planned]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Test on staging store; verify CORS and session alignment.  

4. ⏳ 6.4 Human handoff workflow (UX + ticket status loop)  
Complexity: Medium  
Risk: Medium  
Current issues: No standardized user-visible handoff confirmation.  
Post-fix risks: Medium; confusion if ticket status is not updated.  
Post-fix benefits: Clear escalation and trust improvement.  
Recommendation: Add "handoff created" messages with tracking IDs.  
Precautions (Dev) [Planned]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Confirm ticket creation and return tracking IDs; avoid PII in logs.  

## Phase 7 - Performance & Scaling
1. ⏸️ 7.1 Embeddings caching (post-expansion)  
Complexity: Medium  
Risk: Medium  
Current issues: Embeddings reload on each request.  
Post-fix risks: Medium; cache invalidation and memory usage.  
Post-fix benefits: Lower latency and CPU usage.  
Recommendation: Add cache metrics and reload hook.  
Precautions (Dev) [Deferred]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Deferred]: Implement cache invalidation and memory caps with metrics.  

2. ⏸️ 7.2 Session TTL/Redis (later phase)  
Complexity: High  
Risk: Medium-High  
Current issues: In-memory sessions are not scalable.  
Post-fix risks: Medium-High; Redis schema and lifecycle bugs possible.  
Post-fix benefits: Scalable, consistent sessions across workers.  
Recommendation: Add TTL and session key versioning.  
Precautions (Dev) [Deferred]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Deferred]: Use TTLs, key versioning, and migration plan for schema changes.  

3. ⏳ 7.3 Retry/backoff policies for external systems  
Complexity: Medium  
Risk: Medium  
Current issues: No standard retry/backoff across clients.  
Post-fix risks: Medium; excessive retries can increase latency.  
Post-fix benefits: Higher resilience against transient errors.  
Recommendation: Use capped exponential backoff with jitter.  
Precautions (Dev) [Planned]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Cap retries with jitter; avoid retry storms under outage.  

4. ⏳ 7.4 Async request handling (I/O bound)  
Complexity: Medium-High  
Risk: Medium  
Current issues: Sync request handling can block on network calls (LLM/embeddings).  
Post-fix risks: Medium; improper async use can introduce race conditions.  
Post-fix benefits: Higher throughput and lower tail latency under concurrency.  
Recommendation: Use async endpoints or background worker queue for LLM/embedding calls.  
Precautions (Dev) [Planned]: Start with a staging branch and compare latency under load.  
Precautions (Prod) [Planned]: Enable gradual rollout with monitoring and rollback.  

5. ⏳ 7.5 Rate limiting and backpressure  
Complexity: Medium  
Risk: Medium  
Current issues: No rate limits; system can overload under spikes.  
Post-fix risks: Medium; aggressive limits can block legitimate users.  
Post-fix benefits: Prevents overload and protects latency.  
Recommendation: Add per-IP or per-session limits and reject with a friendly message.  
Precautions (Dev) [Planned]: Start with soft limits and log rate-limit events.  
Precautions (Prod) [Planned]: Monitor rate-limit hit rates and adjust thresholds.  

6. ⏳ 7.6 Queue for LLM/IO heavy tasks  
Complexity: Medium  
Risk: Medium  
Current issues: Long requests block server threads.  
Post-fix risks: Medium; queue misconfig can add latency.  
Post-fix benefits: Stable response under load and predictable throughput.  
Recommendation: Use a lightweight queue (Redis-based) for heavy tasks.  
Precautions (Dev) [Planned]: Keep queue sizes small and set timeouts.  
Precautions (Prod) [Planned]: Add queue depth monitoring and alerting.  

7. ⏳ 7.7 Horizontal scaling (multi-worker + load balancer)  
Complexity: High  
Risk: Medium-High  
Current issues: Single process limits concurrency and availability.  
Post-fix risks: Medium-High; requires shared session store and consistent config.  
Post-fix benefits: Higher availability and throughput.  
Recommendation: Add Redis first, then enable multiple workers behind a load balancer.  
Precautions (Dev) [Planned]: Validate session consistency under multi-worker runs.  
Precautions (Prod) [Planned]: Use health checks and staged traffic rollout.  

## Phase 8 - Observability & QA
1. ⏳ 8.1 PII/Privacy handling policy (log redaction + retention)  
Complexity: Medium  
Risk: Medium  
Current issues: No explicit privacy/redaction policy.  
Post-fix risks: Medium; overly strict redaction can reduce debug value.  
Post-fix benefits: Compliance readiness and safer logging.  
Recommendation: Define a redaction schema before scaling logging.  
Precautions (Dev) [Planned]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Define redaction rules and retention periods; legal review if needed.  

2. ⏳ 8.2 Structured logging (intent, source, errors, L2 ops)  
Complexity: Medium  
Risk: Low-Medium  
Current issues: Logs are not structured for metrics/analysis.  
Post-fix risks: Low-Medium; potential PII exposure if not filtered.  
Post-fix benefits: Observability and easier debugging.  
Recommendation: Redact PII fields at log boundary.  
Precautions (Dev) [Planned]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Redact PII and restrict access; log sampling to reduce noise.  

3. ⏳ 8.3 Prompt/version governance (versioning + rollback)  
Complexity: Medium  
Risk: Medium  
Current issues: Prompt changes are not tracked or rolled back.  
Post-fix risks: Medium; mis-versioning can cause inconsistency.  
Post-fix benefits: Safe prompt changes and faster rollback.  
Recommendation: Store prompts with semantic version tags.  
Precautions (Dev) [Planned]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Version prompts and require rollback plan for changes.  

4. ⏳ 8.4 Quality auditor module (LLM judge + rules)  
Complexity: High  
Risk: Medium-High  
Current issues: No automated quality scoring.  
Post-fix risks: Medium-High; judge bias and increased LLM spend.  
Post-fix benefits: Continuous quality feedback and drift detection.  
Recommendation: Start with rule-based checks before LLM judge.  
Precautions (Dev) [Planned]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Start with small sample; cap costs; check judge bias.  

5. ⏳ 8.5 Reporting dashboard (accuracy, escalation, wrong source)  
Complexity: Medium  
Risk: Medium  
Current issues: No reporting pipeline for KPIs.  
Post-fix risks: Medium; metric definitions may diverge across teams.  
Post-fix benefits: Executive visibility into performance.  
Recommendation: Define KPI owners and metric contracts.  
Precautions (Dev) [Planned]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Define KPI contracts and validate data quality inputs.  

6. ⏳ 8.6 Language + emotion analytics monitoring  
Complexity: Medium  
Risk: Medium  
Current issues: No visibility into language distribution or sentiment drift.  
Post-fix risks: Medium; misinterpreting signals could lead to wrong optimizations.  
Post-fix benefits: Detects drift and guides localization improvements.  
Recommendation: Track language/affect distributions weekly.  
Precautions (Dev) [Planned]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Anonymize data and monitor drift; avoid sensitive labels.  

## Phase 9 - MLOps & Retraining
1. ⏳ 9.1 Log storage pipeline  
Complexity: High  
Risk: Medium-High  
Current issues: Logs are not stored for audit/retraining.  
Post-fix risks: Medium-High; storage growth and compliance issues.  
Post-fix benefits: Enables audits and retraining.  
Recommendation: Encrypt logs and set retention policies.  
Precautions (Dev) [Planned]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Encrypt logs and apply retention limits with access controls.  

2. ⏳ 9.2 15-day retraining cycle  
Complexity: High  
Risk: Medium-High  
Current issues: No retraining cadence.  
Post-fix risks: Medium-High; poor labels can regress performance.  
Post-fix benefits: Model improves over time with real data.  
Recommendation: Add pre-deployment regression gates.  
Precautions (Dev) [Planned]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Use staging, tests, monitoring, and rollback plans before rollout.  

3. ⏳ 9.3 A/B testing deployment pipeline  
Complexity: High  
Risk: Medium-High  
Current issues: No safe rollout mechanism.  
Post-fix risks: Medium-High; mis-configured splits can skew results.  
Post-fix benefits: Safer releases and measurable improvements.  
Recommendation: Start with 5% traffic experiments.  
Precautions (Dev) [Planned]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Use traffic caps and automatic rollback on degradation.  

## Phase 10 - Production Hardening
1. ⏳ 10.1 Infra scaling (EC2 -> ECS when needed)  
Complexity: Medium  
Risk: Medium  
Current issues: Single-instance scaling limits.  
Post-fix risks: Medium; deployment orchestration issues possible.  
Post-fix benefits: Horizontal scaling and resilience.  
Recommendation: Use ECS only after load thresholds are reached.  
Precautions (Dev) [Planned]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Stage rollout and validate health checks; keep rollback path.  

2. ⏳ 10.2 Secrets management + audit controls  
Complexity: Medium  
Risk: Medium  
Current issues: Secrets handled via env vars only.  
Post-fix risks: Medium; misconfigured IAM can block services.  
Post-fix benefits: Stronger security and auditability.  
Recommendation: Centralize secrets in AWS Secrets Manager.  
Precautions (Dev) [Planned]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Least privilege, rotation policy, and audit logs.  

3. ⏳ 10.3 Load testing & SLA validation  
Complexity: Medium  
Risk: Medium  
Current issues: No load/performance validation.  
Post-fix risks: Medium; synthetic tests may not reflect real usage.  
Post-fix benefits: Confidence in production performance.  
Recommendation: Use real traffic replay patterns if available.  
Precautions (Dev) [Planned]: Lightweight version of this step (basic logging, local tests, no production data).  
Precautions (Prod) [Planned]: Use realistic traffic patterns and isolate from production impact.  

4. ⏳ 10.4 Autoscaling policies (CPU/latency/error)  
Complexity: Medium  
Risk: Medium  
Current issues: No automatic scaling rules.  
Post-fix risks: Medium; misconfigured policies can cause cost spikes.  
Post-fix benefits: Stable latency and higher availability under bursts.  
Recommendation: Scale on latency and error rate, not only CPU.  
Precautions (Dev) [Planned]: Test with synthetic load before enabling autoscale.  
Precautions (Prod) [Planned]: Set max caps and rollback thresholds.  

## Deferred Fixes (Explicit)
- Unicode punctuation normalization (optional)
- Embeddings cache (post-expansion)
- Session TTL / Redis (later phase)
- Embeddings/KB versioning (after FAQ expansion)
