# backend/rag/retrieval.py

import json
import os
import logging
from pathlib import Path
from typing import List, Dict, Optional
from openai import OpenAI
from dotenv import load_dotenv
from backend.utils.vector_math import l2_normalize, cosine_similarity

load_dotenv()

client = OpenAI()

log = logging.getLogger("RAG_RETRIEVAL")

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
EMBEDDINGS_PATH = DATA_DIR / "faq_embeddings.json"  # NOTE: file-relative path avoids CWD issues


# ---------------------------------------------------------
# Load embeddings from disk
# ---------------------------------------------------------
def load_faq_embeddings() -> List[Dict]:
    # NOTE: Currently reloads embeddings on each call; see docs/ENGINEERING_NOTES.md.
    # TODO(perf): Cache embeddings in memory and refresh on demand.
    try:
        with open(EMBEDDINGS_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        log.exception("EMBEDDINGS load failed path=%s", EMBEDDINGS_PATH)
        return []

    # Normalize vectors for stable cosine similarity
    for item in data:
        item["embedding"] = l2_normalize(item["embedding"])

    return data


# ---------------------------------------------------------
# Embed user query with fallback to EVAL_MODE
# ---------------------------------------------------------
def embed_user_query(query: str) -> Optional[List[float]]:
    # In EVAL_MODE we should not call OpenAI API
    if os.getenv("EVAL_MODE") == "true":
        log.debug("SEMANTIC embed_skip reason=eval_mode")
        return None

    try:
        response = client.embeddings.create(
            model="text-embedding-3-small",
            input=query
        )
    except Exception as e:
        # Fail safe: skip semantic retrieval on API errors
        log.exception("Embedding call failed; skipping semantic retrieval.")
        log.warning("SEMANTIC embed_skip reason=error error_type=%s", type(e).__name__)
        return None

    return l2_normalize(response.data[0].embedding)


# ---------------------------------------------------------
# Main Retrieval Function (Industry Standard RAG Retrieval)
# ---------------------------------------------------------
def retrieve_relevant_faqs(
    query: str,
    faq_embeddings: Optional[List[Dict]] = None,
    threshold: float = 0.5,
    top_k: int = 3
) -> List[Dict]:
    """
    Industry-grade retrieval that follows Amazon/Alexa + Shopify RAG logic:
    - dynamic threshold for short queries
    - L2-normalized embeddings
    - EVAL_MODE safety (no external API calls)
    - Top-K soft ranking
    """

    # -----------------------------------------------------
    # Load embeddings if not provided
    # -----------------------------------------------------
    if faq_embeddings is None:
        faq_embeddings = load_faq_embeddings()

    # -----------------------------------------------------
    # EVAL_MODE: MUST NOT call OpenAI
    # -----------------------------------------------------
    query_embedding = embed_user_query(query)
    if query_embedding is None:
        # Cannot score without embedding. Return empty.
        return []

    # -----------------------------------------------------
    # Dynamic thresholding
    # Short queries should have softer threshold
    # -----------------------------------------------------
    word_count = len(query.split())

    if word_count <= 2:
        dynamic_threshold = max(0.40, threshold - 0.20)
    elif word_count <= 4:
        dynamic_threshold = max(0.50, threshold - 0.10)
    else:
        dynamic_threshold = threshold

    # -----------------------------------------------------
    # Score each FAQ
    # -----------------------------------------------------
    scored = []

    for faq in faq_embeddings:
        score = cosine_similarity(query_embedding, faq["embedding"])

        if score >= dynamic_threshold:
            scored.append({
                **faq,
                "score": score
            })

    # -----------------------------------------------------
    # Sort by score descending
    # -----------------------------------------------------
    scored.sort(key=lambda x: x["score"], reverse=True)

    return scored[:top_k]
