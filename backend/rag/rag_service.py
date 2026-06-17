from backend.rag.l1_router import l1_router, capability_guard  # NOTE: guardrails reused before LLM fallback
from backend.intent.intent_router import detect_intent
from backend.rag.capability_guard import determine_capability
from backend.systems.system_router import route_system_intent
from backend.rag.rag_answer import generate_rag_answer

import json
import uuid
import re
import os
import logging
from pathlib import Path

# ============== LOGGING ==============
_LOG = logging.getLogger("chatbot")
_DEBUG_LOG = logging.getLogger("chatbot.debug")

# ================= DEBUG =================
def dbg(stage: str, **kwargs):
    _DEBUG_LOG.debug(json.dumps({"stage": stage, **kwargs}, default=str))
# =========================================

def _log_turn(session_id: str, response: dict, l1_match: dict | None = None, intent: str | None = None):
    """
    Minimal, PII-safe structured logging. No user text, no IDs.
    """
    payload = {
        "turn_id": str(uuid.uuid4()),
        "session_id": session_id,
        "l1_faq_key": l1_match.get("faq_key") if l1_match else None,
        "l1_score": round(l1_match.get("score", 0.0), 3) if l1_match else None,
        "intent": intent,
        "response_type": response.get("type"),
        "source": response.get("source", "NONE"),
        "eval_mode": os.getenv("EVAL_MODE", "").lower() == "true",
    }
    _LOG.info(json.dumps(payload, ensure_ascii=True))

def _respond(session_id: str, response: dict, l1_match: dict | None = None, intent: str | None = None):
    response = _apply_tone(response)
    _log_turn(session_id, response, l1_match=l1_match, intent=intent)
    return response
# ===============================================

# =============== ENTITIES =================
ORDER_ID_REGEX = re.compile(r"\b\d{4,}\b")
TRANSACTION_ID_REGEX = re.compile(
    r"\b(?:txn|transaction|payment|reference|ref)\s*(?:id|no|number)?\s*[:#]?\s*([A-Za-z0-9]{4,})\b",
    re.IGNORECASE
)
QUOTED_PRODUCT_REGEX = re.compile(r"[\"']([^\"']{2,60})[\"']")
PRODUCT_NAME_REGEX = re.compile(
    r"\b(?:product|item)\s*(?:name)?\s*[:\-]?\s*([A-Za-z0-9][A-Za-z0-9 \-]{1,60})",
    re.IGNORECASE
)

def extract_entities(text: str) -> dict:
    entities = {}
    m = ORDER_ID_REGEX.search(text)
    if m:
        entities["order_id"] = m.group()

    tm = TRANSACTION_ID_REGEX.search(text)
    if tm:
        candidate = tm.group(1)
        if any(ch.isdigit() for ch in candidate):
            entities["transaction_id"] = candidate

    pm = QUOTED_PRODUCT_REGEX.search(text)
    if not pm:
        pm = PRODUCT_NAME_REGEX.search(text)
    if pm:
        raw = pm.group(1).strip()
        cleaned = re.split(
            r"\b(in stock|available|availability|please|now|currently)\b",
            raw,
            maxsplit=1,
            flags=re.IGNORECASE
        )[0].strip(" -:")
        if cleaned and re.search(r"[A-Za-z]", cleaned):
            entities["product_name"] = cleaned

    return entities
# =========================================

_SESSIONS = {}
ACCEPTANCE_WORDS = {"yes", "ok", "okay", "sure", "please", "yeah", "yep"}
DECLINE_WORDS = {"no", "nope", "nah", "not now", "later"}
REFUSAL_MESSAGE = "I'm not sure how to help with that."
L3_REFUSAL_MESSAGE = "This requires human support."
DEFAULT_USER_NAME = os.getenv("DEFAULT_USER_NAME", "Dishank")
GREETING_WORDS = {"hi", "hello", "hey", "good morning", "good afternoon", "good evening"}
FILLER_WORDS = {"sorry", "please", "pls", "hey", "hi", "hello", "thanks", "thank", "ok", "okay"}
SUPPORT_KEYWORDS = {
    "agent",
    "human",
    "representative",
    "customer support",
    "support agent",
    "talk to agent",
    "talk to support",
    "live agent",
}
COMPENSATION_KEYWORDS = {"compensate", "compensation", "refund for delay", "late delivery"}

# Ambiguity clarification menus (deterministic)
CLARIFY_MENUS = {
    "order": [
        "Track an order",
        "Cancel an order",
        "Return or refund",
        "Order delivery time",
        "Something else",
    ],
    "payment": [
        "Payment status",
        "Payment failed",
        "Refund status",
        "Payment methods",
        "Something else",
    ],
    "refund": [
        "Refund status",
        "Refund time",
        "Return or refund policy",
        "Something else",
    ],
    "return": [
        "Return policy",
        "Return process",
        "Return eligibility",
        "Something else",
    ],
    "delivery": [
        "Delivery time",
        "Order status",
        "Order delay",
        "Something else",
    ],
    "complaint": [
        "File a complaint",
        "Complaint resolution time",
        "Something else",
    ],
}
CLARIFY_KEYWORDS = {
    "order": {
        "track": "Track an order",
        "tracking": "Track an order",
        "status": "Track an order",
        "where": "Track an order",
        "cancel": "Cancel an order",
        "cancellation": "Cancel an order",
        "return": "Return or refund",
        "refund": "Return or refund",
        "delivery": "Order delivery time",
        "eta": "Order delivery time",
        "time": "Order delivery time",
    },
    "payment": {
        "status": "Payment status",
        "failed": "Payment failed",
        "declined": "Payment failed",
        "refund": "Refund status",
        "method": "Payment methods",
        "methods": "Payment methods",
    },
    "refund": {
        "status": "Refund status",
        "time": "Refund time",
        "policy": "Return or refund policy",
        "return": "Return or refund policy",
    },
    "return": {
        "policy": "Return policy",
        "process": "Return process",
        "eligibility": "Return eligibility",
        "refund": "Return or refund policy",
    },
    "delivery": {
        "time": "Delivery time",
        "eta": "Delivery time",
        "delay": "Order delay",
        "status": "Order status",
    },
    "complaint": {
        "file": "File a complaint",
        "raise": "File a complaint",
        "resolution": "Complaint resolution time",
        "time": "Complaint resolution time",
    },
}
CLARIFY_OPTION_QUERY = {
    "Track an order": "order status",
    "Cancel an order": "cancel my order",
    "Return or refund": "return policy",
    "Order delivery time": "delivery time",
    "Payment status": "payment status",
    "Payment failed": "payment failed",
    "Refund status": "refund status",
    "Payment methods": "payment methods",
    "Refund time": "refund time",
    "Return or refund policy": "return policy",
    "Return policy": "return policy",
    "Return process": "return process",
    "Return eligibility": "return eligibility",
    "Delivery time": "delivery time",
    "Order status": "order status",
    "Order delay": "order delay",
    "File a complaint": "file a complaint",
    "Complaint resolution time": "complaint resolution time",
    "Something else": "something else"
}

BASE_DIR = Path(__file__).resolve().parents[1]
KB_DIR = BASE_DIR / "kb"  # NOTE: file-relative KB paths avoid CWD issues

def _load_json_safe(path: Path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        _LOG.exception("KB load failed path=%s", path)
        return default

def _get_session(session_id: str):
    if session_id not in _SESSIONS:
        _SESSIONS[session_id] = {
            "pending_intent": None,
            "awaiting_intent": None,
            "awaiting_turn": None,
            "l1_entities": {},
            "slots": {},
            "turn": 0,
            "awaiting_followup": False,
            "awaiting_clarify": None,
            "awaiting_freeform": False,
            "clarify_context": None
        }
    return _SESSIONS[session_id]

INTENT_SLOTS = _load_json_safe(KB_DIR / "intent_slots.json", {})
SLOT_VALIDATIONS = _load_json_safe(KB_DIR / "slot_validations.json", {})
FAQ_CAPABILITIES = _load_json_safe(KB_DIR / "faq_capabilities.json", {})

def _validate_slot(slot: str, value: str) -> bool:
    value = value.strip()
    if not value:
        return False

    rule = SLOT_VALIDATIONS.get(slot)
    if not rule:
        return True

    rule_type = rule.get("type")

    if rule_type == "regex":
        pattern = rule.get("pattern")
        if not pattern:
            return False
        return bool(re.fullmatch(pattern, value))

    if rule_type == "min_len":
        min_len = int(rule.get("min_len", 1))
        return len(value) >= min_len

    return False

def _is_acceptance(text: str) -> bool:
    return bool(set(text.lower().split()) & ACCEPTANCE_WORDS)

def _is_decline(text: str) -> bool:
    return bool(set(text.lower().split()) & DECLINE_WORDS)

def _is_greeting(text: str) -> bool:
    t = text.lower().strip()
    if not t:
        return False
    # normalize to letters only for greeting detection
    t = re.sub(r"[^a-z]", "", t)
    if not t:
        return False
    if t in GREETING_WORDS:
        return True
    # tolerate repeated letters: hi, hiiii, hey, heyyy, hello, hellooo, heya, heyyaa
    if re.fullmatch(r"(hi+|hey+|hello+|heya+|hiya+)", t):
        return True
    return False

def _get_user_name(user_name: str | None) -> str:
    if user_name and user_name.strip():
        cleaned = re.sub(r"^[,\s]+", "", user_name.strip())
        return cleaned or DEFAULT_USER_NAME
    return DEFAULT_USER_NAME

def _is_support_request(text: str) -> bool:
    t = text.lower()
    return any(k in t for k in SUPPORT_KEYWORDS)

def _is_compensation_request(text: str) -> bool:
    t = text.lower()
    if any(k in t for k in COMPENSATION_KEYWORDS):
        return True
    if "compensat" in t and any(k in t for k in ("delay", "late", "delivery", "order")):
        return True
    return False

def _clarify_key(text: str) -> str | None:
    tokens = re.findall(r"[A-Za-z0-9]+", text.lower())
    tokens = [t for t in tokens if t not in FILLER_WORDS]
    if not tokens:
        return None
    if len(tokens) == 1 and tokens[0] in CLARIFY_MENUS:
        return tokens[0]
    if len(tokens) == 2 and tokens[0] in {"my", "the", "an", "a", "your"} and tokens[1] in CLARIFY_MENUS:
        return tokens[1]
    return None

def _build_clarify_message(key: str) -> str:
    options = CLARIFY_MENUS.get(key, [])
    lines = "\n".join([f"- {opt}" for opt in options])
    return (
        f"Could you please clarify what you mean by \"{key}\"?\n"
        "Do you want me to:\n"
        f"{lines}"
    )

def _resolve_clarify_reply(key: str, text: str) -> str | None:
    t = text.lower().strip()
    if not t:
        return None
    if "something else" in t or t == "else":
        return "__freeform__"
    keyword_map = CLARIFY_KEYWORDS.get(key, {})
    for keyword, option in keyword_map.items():
        if keyword in t:
            return option
    return None

def _option_to_query(option: str) -> str:
    return CLARIFY_OPTION_QUERY.get(option, option)

def _apply_tone(response: dict) -> dict:
    rtype = response.get("type")
    msg = response.get("message", "")

    if rtype == "GREETING":
        msg = msg
    elif rtype == "ANSWER":
        msg = msg
    elif rtype == "SLOT_REQUEST":
        msg = f"Sure, {msg}"
    elif rtype == "SYSTEM_RESPONSE":
        msg = f"Here is the update:\n{msg}"
    elif rtype == "REFUSAL":
        if response.get("source") == "L3":
            msg = msg or "I'm sorry, this needs human support. Please contact support."
        else:
            msg = (
                "I can't help with that right now. I can answer questions about "
                "orders, returns, payments, and delivery. For account or order help, "
                "please contact support."
            )
            if not response.get("source"):
                response["source"] = "REFUSAL"
    elif rtype == "CLARIFY":
        msg = msg

    response["message"] = msg
    return response

# ================= MAIN ===================
def answer_with_rag(query: str, session_id: str | None = None, user_name: str | None = None):

    if not session_id:
        session_id = str(uuid.uuid4())

    session = _get_session(session_id)
    session["turn"] += 1
    eval_pure_l2 = os.getenv("EVAL_PURE_L2", "").lower() == "true"
    l2_enabled = eval_pure_l2 or (os.getenv("L2_ENABLED", "false").lower() == "true")

    if session.get("awaiting_followup"):
        if _is_acceptance(query):
            session["awaiting_followup"] = False
            return _respond(session_id, {
                "type": "ANSWER",
                "message": "Sure, what do you need help with?",
                "source": "FOLLOWUP"
            })
        if _is_decline(query):
            session["awaiting_followup"] = False
            return _respond(session_id, {
                "type": "ANSWER",
                "message": "Thank you for using Ziglychan. Hope you have a good day.",
                "source": "FOLLOWUP"
            })
        session["awaiting_followup"] = False

    if _is_greeting(query):
        name = _get_user_name(user_name) or "user"
        return _respond(session_id, {
            "type": "GREETING",
            "message": f"Hi {name}! How can I help you today?",
            "source": "GREETING"
        })

    if _is_support_request(query):
        return _respond(session_id, {
            "type": "REFUSAL",
            "message": "I'm sorry, this needs human support. Please contact support.",
            "source": "L3"
        })

    if _is_compensation_request(query):
        return _respond(session_id, {
            "type": "REFUSAL",
            "message": "I'm sorry about the delay. This needs human support. Please contact support.",
            "source": "L3"
        })

    if session.get("awaiting_clarify"):
        clarify_key = session["awaiting_clarify"]
        session["awaiting_clarify"] = None
        resolved = _resolve_clarify_reply(clarify_key, query)
        if resolved == "__freeform__":
            session["awaiting_freeform"] = True
            session["clarify_context"] = clarify_key
            return _respond(session_id, {
                "type": "ANSWER",
                "message": "Sure, please describe what you need help with.",
                "source": "CLARIFY"
            })
        if resolved:
            query = _option_to_query(resolved)
            session["clarify_context"] = None

    if session.get("awaiting_freeform"):
        clarify_key = session.get("clarify_context")
        session["awaiting_freeform"] = False
        session["clarify_context"] = None
        if clarify_key:
            resolved = _resolve_clarify_reply(clarify_key, query)
            if resolved and resolved != "__freeform__":
                query = _option_to_query(resolved)

    if eval_pure_l2:
        session["awaiting_intent"] = None
        session["awaiting_turn"] = None
        session["l1_entities"] = {}
    if not l2_enabled:
        session["pending_intent"] = None
        session["awaiting_intent"] = None
        session["awaiting_turn"] = None
        session["l1_entities"] = {}

    entities = extract_entities(query)
    dbg("ENTITIES", text=query, entities=entities)
    dbg("STATE", session=session)

    # =====================================================
    # AMBIGUITY CLARIFICATION (DETERMINISTIC)
    # =====================================================
    if not eval_pure_l2 and not session["pending_intent"] and not session["awaiting_intent"]:
        clarify_key = _clarify_key(query)
        if clarify_key and not entities:
            session["awaiting_clarify"] = clarify_key
            return _respond(session_id, {
                "type": "CLARIFY",
                "message": _build_clarify_message(clarify_key),
                "source": "CLARIFY"
            })

    # =====================================================
    # ACTIVE L2 FLOW (EXECUTE ASAP)
    # =====================================================
    # =====================================================
    # L1 FAQ
    # =====================================================
    # TODO(future): When L2 slot contracts are defined for order_delay, return_process,
    # payment_success_not_confirmed, and payment_failed_deducted, upgrade their
    # capabilities back to L2 and add intent_slots entries.
    if not eval_pure_l2:
        l1 = l1_router(query)
        dbg("L1", match=l1)

        if l1:
            faq_key = l1["faq_key"]
            capability = FAQ_CAPABILITIES.get(faq_key)

            rephrased = generate_rag_answer(query, l1["answer"])

            if capability in {"L2", "L1_OR_L2"} and l2_enabled:
                session["awaiting_intent"] = faq_key
                session["awaiting_turn"] = session["turn"]
                session["l1_entities"] = entities
                dbg("AWAITING_INTENT_SET", intent=session["awaiting_intent"])
                dbg("LLM_REPHRASE_CALL", enabled=True, reason="L1_FAQ", context_len=len(l1["answer"]))

                # NOTE: CTA is appended here to keep KB answers clean and consistent.
                # TODO(flow): Persist L1 entities when CTA is set so "yes" doesn't re-prompt.
                # TODO(future): Decide CTA ownership (KB vs system) to avoid duplicate prompts.
                return _respond(session_id, {
                    "type": "ANSWER",
                    "message": f"{rephrased} If you want me to check this for you, just say yes.",
                    "source": "L1"
                }, l1_match=l1, intent=faq_key)

            dbg("LLM_REPHRASE_CALL", enabled=True, reason="L1_FAQ", context_len=len(l1["answer"]))
            session["awaiting_followup"] = True
            return _respond(session_id, {
                "type": "ANSWER",
                "message": f"{rephrased}\n\nDo you need any other help?",
                "source": "L1"
            }, l1_match=l1, intent=faq_key)

    # =====================================================
    # AWAITING_INTENT BRIDGE
    # =====================================================
    if l2_enabled and session["awaiting_intent"]:
        intent = session["awaiting_intent"]
        intent_key = intent.lower()
        slot_cfg = INTENT_SLOTS.get(intent_key)

        # If intent is invalid, clear and continue
        if not slot_cfg:
            session["awaiting_intent"] = None
            session["awaiting_turn"] = None
            session["l1_entities"] = {}
        else:
            # decay
            if session["turn"] - session["awaiting_turn"] > 1:
                dbg("AWAITING_DECAY", intent=intent)
                session["awaiting_intent"] = None
                session["awaiting_turn"] = None
                session["l1_entities"] = {}
            else:
                l1_entities = session.get("l1_entities") or {}
                # Explicit opt-in: acceptance OR direct slot provision
                if entities:
                    dbg("ENTITY_ACCEPTED", intent=intent, entities=entities)
                    session["pending_intent"] = intent
                    session["slots"] = {**l1_entities, **entities}
                    session["awaiting_intent"] = None
                    session["awaiting_turn"] = None
                    session["l1_entities"] = {}
                elif _is_acceptance(query):
                    dbg("CONFIRM_ACCEPTED", intent=intent)
                    session["pending_intent"] = intent
                    session["slots"] = l1_entities
                    session["awaiting_intent"] = None
                    session["awaiting_turn"] = None
                    session["l1_entities"] = {}
                else:
                    # Direct slot input (no confirmation) for inventory check
                    if intent_key == "inventory_check":
                        if _validate_slot("product_name", query):
                            dbg(
                                "DIRECT_SLOT_ACCEPTED",
                                intent=intent,
                                slot="product_name",
                                value=query.strip(),
                            )
                            session["pending_intent"] = intent
                            session["slots"] = {**l1_entities, "product_name": query.strip()}
                            session["awaiting_intent"] = None
                            session["awaiting_turn"] = None
                            session["l1_entities"] = {}

    
    # =====================================================
    # ACTIVE L2 FLOW (SINGLE EXECUTION PATH)
    # =====================================================
    if l2_enabled and session["pending_intent"]:
        intent = session["pending_intent"]
        intent_key = intent.lower()
        slot_cfg = INTENT_SLOTS.get(intent_key)

        # Safety: invalid intent in session
        if not slot_cfg:
            session["pending_intent"] = None
            session["slots"] = {}
            session["l1_entities"] = {}
            return _respond(session_id, {
                "type": "REFUSAL",
                "message": REFUSAL_MESSAGE
            }, intent=intent)

        # merge entities if present
        session["slots"].update(entities)

        required = slot_cfg.get("required_slots", [])

        # Try to validate current query for first missing slot (if no entities)
        if not entities and not _is_acceptance(query):
            for slot in required:
                if slot not in session["slots"] and _validate_slot(slot, query):
                    session["slots"][slot] = query.strip()
                    break

        missing = [s for s in required if s not in session["slots"]]

        if missing:
            return _respond(session_id, {
                "type": "SLOT_REQUEST",
                "message": slot_cfg["prompt"],
                "source": "L2_SLOT_PROMPT"
            }, intent=intent)

        dbg("L2_EXECUTE", intent=intent, slots=session["slots"])

        system_response = route_system_intent(intent, session["slots"])
        dbg("LLM_REPHRASE_CALL", enabled=True, context_len=len(system_response))

        session["pending_intent"] = None
        session["slots"] = {}
        session["l1_entities"] = {}

        session["awaiting_followup"] = True
        return _respond(session_id, {
            "type": "SYSTEM_RESPONSE",
            "message": f"{generate_rag_answer(query, system_response)}\n\nDo you need any other help?",
            "source": "L2"
        }, intent=intent)

    # =====================================================
    # LLM INTENT (LAST RESORT ONLY)
    # =====================================================
    # NOTE: Enforce L1 guardrails before LLM fallback
    if capability_guard(query.lower()):
        return _respond(session_id, {
            "type": "REFUSAL",
            "message": REFUSAL_MESSAGE
        })

    # If L2 is disabled, refuse safely after L1 miss (no LLM intent needed).
    if not l2_enabled:
        return _respond(session_id, {
            "type": "REFUSAL",
            "message": REFUSAL_MESSAGE
        })

    intent_result = detect_intent(query)
    dbg("INTENT", result=intent_result)

    if intent_result.get("status") != "PASS":
        return _respond(session_id, {
            "type": "REFUSAL",
            "message": REFUSAL_MESSAGE
        })

    raw_intent = intent_result["intent"]

    # Map LLM intents to internal intents
    INTENT_MAP = {
        "FAQ": "faq",
        "ORDER_STATUS": "order_status",
        "ORDER_CANCELLATION": "order_cancellation",
        "CANCEL_AFTER_SHIP": "cancel_after_ship",
        "RETURN_REQUEST": "return_request",
        "REFUND_STATUS": "refund_status",
        "PAYMENT_STATUS": "payment_status",
        "DELIVERY_TIME": "delivery_time",
        "INVENTORY_CHECK": "inventory_check",
        "COMPLAINT": "complaint_raise",
        "OUT_OF_SCOPE": None
    }

    intent = INTENT_MAP.get(raw_intent)

    if not intent:
        return _respond(session_id, {
            "type": "REFUSAL",
            "message": REFUSAL_MESSAGE
        })

    # If LLM says FAQ, we still do not answer since L1 already failed
    if intent == "faq":
        return {
            "type": "REFUSAL",
            "message": REFUSAL_MESSAGE
        }

    capability = determine_capability(intent)
    dbg("CAPABILITY", intent=intent, level=capability)

    if capability == "L3":
        return _respond(session_id, {
            "type": "REFUSAL",
            "message": L3_REFUSAL_MESSAGE,
            "source": "L3"
        }, intent=intent)

    # =====================================================
    # STRICT L2 EXECUTION GUARD (IMPORTANT)
    # =====================================================
    intent_key = intent.lower()
    slot_cfg = INTENT_SLOTS.get(intent_key)

    # If we don't have slot config, do NOT start L2
    if not slot_cfg:
        return _respond(session_id, {
            "type": "REFUSAL",
            "message": REFUSAL_MESSAGE
        }, intent=intent)

    # Start L2 safely
    session["pending_intent"] = intent
    session["slots"] = entities
    session["l1_entities"] = {}

    return _respond(session_id, {
        "type": "SLOT_REQUEST",
        "message": slot_cfg["prompt"],
        "source": "L2_SLOT_PROMPT"
    }, intent=intent)
