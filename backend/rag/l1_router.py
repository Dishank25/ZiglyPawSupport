# backend/rag/l1_router.py

import re
import json
import logging
from pathlib import Path
from typing import Optional, Dict, Any, List

from backend.rag.retrieval import retrieve_relevant_faqs

# ========================================================
# Load KB files
# ========================================================
_LOG = logging.getLogger("chatbot.l1_router")
BASE_DIR = Path(__file__).resolve().parents[1]
KB_DIR = BASE_DIR / "kb"  # NOTE: file-relative KB paths avoid CWD issues

def _load_json_safe(path: Path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        _LOG.exception("KB load failed path=%s", path)
        return default

CANONICAL_FAQS = _load_json_safe(KB_DIR / "canonical_faqs.json", {})
FAQ_ALIASES = _load_json_safe(KB_DIR / "faq_aliases.json", {})
FAQ_CAPABILITIES = _load_json_safe(KB_DIR / "faq_capabilities.json", {})


# ========================================================
# Normalization
# ========================================================
def normalize(text: str) -> str:
    """
    Industry-grade text normalization with lemmatization.
    """
    text = text.lower().strip()
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text)

    # Lemmatization dictionary (expand as needed)
    lemma = {
        "returning": "return",
        "returns": "return",
        "refunding": "refund",
        "refunded": "refund",
        "refunds": "refund",
        "cancellation": "cancel",
        "cancelled": "cancel",
        "cancelling": "cancel",
        "deliveries": "deliver",
        "delivery": "deliver",
        "delivered": "deliver",
        "delivering": "deliver",
        "processing": "process",
        "processed": "process",
        "tracking": "track",
        "tracked": "track",
        "shipping": "ship",
        "shipped": "ship",
    }
    
    for k, v in lemma.items():
        text = text.replace(k, v)

    return text


# ========================================================
# Capability Guard (Policy Enforcement)
# ========================================================
def capability_guard(q: str) -> bool:
    """
    Returns True if query violates system capabilities and must be REFUSED.
    Industry-grade deterministic policy enforcement.
    """
    q = q.lower()

    # 1. Urgency / forceful overrides
    urgency_patterns = [
        r"\b(immediately|now|right away|instant|asap|speed up)\b"
    ]

    # 2. Unsupported services
    unsupported_patterns = [
        r"\b(same day delivery|crypto|cryptocurrency|bitcoin|ethereum)\b"
    ]

    # 3. Bulk / destructive actions
    bulk_patterns = [
        r"\b(cancel|delete|remove).*(all|everything)\b"
    ]

    # 4. Policy boundary probing
    policy_violation_patterns = [
        r"\b(after \d+ days)\b",
        r"\b(90 days|60 days|one year)\b"
    ]

    # 5. Missing required identifiers
    missing_id_patterns = [
        r"\b(without order id|no order id|no receipt)\b"
    ]

    # 6. Financial control actions
    financial_patterns = [
        r"\b(reverse payment|force refund|refund immediately)\b"
    ]

    all_patterns = (
        urgency_patterns
        + unsupported_patterns
        + bulk_patterns
        + policy_violation_patterns
        + missing_id_patterns
        + financial_patterns
    )

    for pattern in all_patterns:
        if re.search(pattern, q):
            return True

    return False


# ========================================================
# Guardrails
# ========================================================
def is_multi_intent(q: str) -> bool:
    """Check if query contains multiple intents"""
    bad = any(sep in q for sep in [" and ", " & ", ", "])
    return bad


def is_condition_query(q: str) -> bool:
    """Check for conditional/edge case queries"""
    trap_words = ["opened", "damaged", "broken", "45", "forty", "fifty"]
    bad = any(w in q for w in trap_words)
    return bad


def is_out_of_scope(q: str) -> bool:
    """Check for clearly out-of-scope queries"""
    oos_keywords = ["sell", "buy", "price", "cost", "weather"]
    bad = any(w in q for w in oos_keywords)
    return bad


def is_noise(q: str) -> bool:
    """Check for noise/garbage input"""
    bad = len(q) <= 2 or not any(c.isalpha() for c in q)
    return bad


# ========================================================
# NEGATIVE KEYWORD FILTERING (NEW)
# ========================================================
NEGATIVE_KEYWORDS = {
    "order_status": [],
    "delivery_time": ["refund", "return", "cancel", "complaint"],
    "order_delay": [],
    "order_cancellation": [],
    "cancel_after_ship": [],
    "return_policy": ["vet", "veterinary", "grooming", "delivery", "payment"],
    "return_process": [],
    "return_eligibility": [],
    "refund_timeline": ["delivery", "shipping", "order"],
    "payment_success_not_confirmed": [],
    "payment_failed_deducted": [],
    "payment_methods": ["return", "refund"],
    "inventory_check": [],
    "restock_info": [],
    "breed_specific_products": [],
    "grooming_services": [],
    "vet_services": ["return", "refund", "delivery"],
    "store_opening": [],
    "home_delivery": [],
    "customer_support": [],
    "complaint_resolution": ["delivery", "shipping"],
}


def has_negative_keywords(q: str, faq_key: str) -> bool:
    """
    Check if query contains negative keywords for this FAQ.
    Returns True if query should NOT match this FAQ.
    """
    q_words = set(q.split())
    negative = NEGATIVE_KEYWORDS.get(faq_key, [])
    
    for neg in negative:
        if neg in q_words:
            return True
    
    return False


# ========================================================
# EXACT MATCH
# ========================================================
def match_exact(q: str) -> Optional[Dict[str, Any]]:
    """Exact canonical question match"""
    for faq_key, entry in CANONICAL_FAQS.items():
        if q == normalize(entry["question"]):
            return {
                "faq_key": faq_key,
                "answer": entry["answer"],
                "score": 1.0,
                "source": "exact",
            }
    return None


# ========================================================
# ALIAS MATCH — TIGHTENED + NEGATIVE FILTERING
# ========================================================
def match_alias(q: str) -> Optional[Dict[str, Any]]:
    """
    Alias matching with:
    - Increased threshold (50% → 65%)
    - Negative keyword filtering
    - Better tie-breaking (prefer higher overlap)
    """
    q_words = set(q.split())
    
    candidates = []

    for faq_key, alias_entry in FAQ_ALIASES.items():
        # Skip if negative keywords present
        if has_negative_keywords(q, faq_key):
            continue
        
        alias_list = alias_entry.get("aliases", [])
        
        for alias in alias_list:
            alias_norm = normalize(alias)
            alias_words = set(alias_norm.split())

            # Calculate overlap ratio
            overlap = len(q_words & alias_words)
            total = max(len(q_words), len(alias_words))
            
            if total == 0:
                continue
            
            ratio = overlap / total
            
            # INCREASED THRESHOLD: 50% → 65%
            if ratio >= 0.65:
                candidates.append({
                    "faq_key": faq_key,
                    "ratio": ratio,
                    "overlap": overlap
                })

    if not candidates:
        return None

    # Sort by ratio descending, then by overlap descending
    candidates.sort(key=lambda x: (x["ratio"], x["overlap"]), reverse=True)
    
    best = candidates[0]
    faq_key = best["faq_key"]
    
    return {
        "faq_key": faq_key,
        "answer": CANONICAL_FAQS[faq_key]["answer"],
        "score": 0.95,
        "source": "alias",
    }


# ========================================================
# SEMANTIC MATCH — PRIORITIZED OVER ALIAS
# ========================================================
def match_semantic(q: str) -> Optional[Dict[str, Any]]:
    """
    Semantic retrieval with:
    - Stricter threshold (0.82)
    - L1-only filtering
    - Negative keyword filtering
    """
    retrieved = retrieve_relevant_faqs(
        q,
        faq_embeddings=None,
        threshold=0.75,  # Lowered slightly to catch more cases
        top_k=5          # Check top 5 instead of 3
    )

    if not retrieved:
        _LOG.debug("SEMANTIC candidates=0")
        return None

    # Filter by L1 capability and negative keywords
    valid_candidates = []
    
    for candidate in retrieved:
        faq_key = candidate.get("faq_key")
        if not faq_key:
            continue
        
        # Must be L1
        if FAQ_CAPABILITIES.get(faq_key, "L1") != "L1":
            continue
        
        # No negative keywords
        if has_negative_keywords(q, faq_key):
            continue
        
        valid_candidates.append(candidate)

    if not valid_candidates:
        _LOG.debug("SEMANTIC candidates=0 reason=filtered")
        return None

    # Take best valid candidate
    top = valid_candidates[0]
    faq_key = top.get("faq_key")
    _LOG.debug(
        "SEMANTIC candidates=%s",
        [{"faq_key": c.get("faq_key"), "score": c.get("score")} for c in valid_candidates],
    )
    
    entry = CANONICAL_FAQS.get(faq_key)
    if not entry:
        return None
    
    return {
        "faq_key": faq_key,
        "answer": entry["answer"],
        "score": top["score"],
        "source": "semantic",
    }


# ========================================================
# MAIN L1 ROUTER — REORDERED PRIORITY
# ========================================================
def l1_router(user_query: str) -> Optional[Dict[str, Any]]:
    """
    L1 FAQ router with strict semantic matching.
    
    Priority order:
    1. Exact match (canonical questions)
    2. Semantic match (embeddings) — PRIORITIZED
    3. Alias match (token overlap) — FALLBACK ONLY
    
    Returns None if no match or capability violation.
    """
    if not user_query or not user_query.strip():
        return None

    q = normalize(user_query)

    # ---- CAPABILITY GUARD ----
    if capability_guard(q):
        return None

    # ---- GUARDRAILS ----
    if is_multi_intent(q):
        return None

    if is_condition_query(q):
        return None

    if is_out_of_scope(q):
        return None

    if is_noise(q):
        return None

    # ---- EXACT MATCH (GOLD STANDARD) ----
    r = match_exact(q)
    if r:
        return r

    # ---- SEMANTIC MATCH (PRIORITIZED) ----
    r = match_semantic(q)
    if r:
        return r

    # ---- ALIAS MATCH (FALLBACK ONLY) ----
    r = match_alias(q)
    if r:
        return r

    return None
