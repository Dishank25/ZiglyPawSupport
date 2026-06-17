# backend/intent/intent_router.py

from typing import Dict, Any, Optional
import os
import logging

from backend.intent.llm_intent import detect_intent_llm
from backend.intent.demo_intent import detect_intent_demo

# NOTE: Intent taxonomy is intentionally minimal for now; expansion is deferred.
# See docs/ENGINEERING_NOTES.md for the intent drift plan.

log = logging.getLogger("INTENT_ROUTER")

def _normalize_intent(
    intent: Optional[str],
    source: str,
    confidence: float = 0.7,
) -> Dict[str, Any]:
    """
    Normalize intent output to a single strict schema.
    """
    if not intent or intent == "OUT_OF_SCOPE":
        return {
            "status": "REFUSAL",
            "intent": None,
            "confidence": 0.0,
            "source": source,
        }

    return {
        "status": "PASS",
        "intent": intent,
        "confidence": confidence,
        "source": source,
    }

def detect_intent(user_query: str) -> Dict[str, Any]:
    """
    Detect intent ONLY.

    ❌ Does NOT answer
    ❌ Does NOT prompt slots
    ❌ Does NOT route systems
    ❌ Does NOT apply capability logic

    Returns:
    {
        status: PASS | REFUSAL
        intent: str | None
        confidence: float
        source: rules | llm
    }
    """

    if not user_query or not user_query.strip():
        return _normalize_intent(None, source="rules", confidence=0.0)

    try:
        # Read INTENT_MODE at runtime so eval overrides are honored
        intent_mode = os.getenv("INTENT_MODE", "LLM").upper()
        # TODO(future): Expand intent taxonomy beyond FAQ/ORDER_STATUS/COMPLAINT/OUT_OF_SCOPE.
        if intent_mode == "LLM":
            try:
                raw_intent = detect_intent_llm(user_query)
            except Exception as e:
                # Fail safe: fallback to DEMO classifier if LLM intent fails
                log.exception("LLM intent failed; falling back to DEMO.")
                log.warning("INTENT_ROUTER llm_failed reason=%s", type(e).__name__)
                raw_intent = detect_intent_demo(user_query)
                return _normalize_intent(raw_intent, source="rules", confidence=0.6)

            # Defensive normalization — LLM may return garbage
            if isinstance(raw_intent, dict):
                intent = raw_intent.get("intent")
                confidence = float(raw_intent.get("confidence", 0.7))
            elif isinstance(raw_intent, str):
                intent = raw_intent
                confidence = 0.7
            else:
                intent = None
                confidence = 0.0

            return _normalize_intent(intent, source="llm", confidence=confidence)

        # DEMO / RULE MODE (default)
        raw_intent = detect_intent_demo(user_query)

        return _normalize_intent(raw_intent, source="rules", confidence=0.9)

    except Exception as e:
        # Hard safety net — intent router must NEVER crash pipeline
        log.error("INTENT_ROUTER error=%s", type(e).__name__)
        return {
            "status": "REFUSAL",
            "intent": None,
            "confidence": 0.0,
            "source": "error",  
        }
