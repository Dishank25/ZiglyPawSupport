# backend/rag/embeddings.py

import json
import os
from pathlib import Path
from typing import List, Dict
from dotenv import load_dotenv
from openai import OpenAI
from backend.utils.vector_math import l2_normalize

# Load environment variables
load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

BASE_DIR = Path(__file__).resolve().parents[1]
KB_DIR = BASE_DIR / "kb"
DATA_DIR = BASE_DIR / "data"  # NOTE: file-relative paths avoid CWD issues
CANONICAL_FAQ_PATH = KB_DIR / "canonical_faqs.json"
ALIASES_PATH = KB_DIR / "faq_aliases.json"
OUTPUT_PATH = DATA_DIR / "faq_embeddings.json"

EMBEDDING_MODEL = "text-embedding-3-small"


# ---------------------------------------------------------
# Generate embedding for text (EVAL_MODE safe)
# ---------------------------------------------------------
def embed(text: str) -> List[float]:
    if os.getenv("EVAL_MODE") == "true":
        raise RuntimeError("❌ Cannot generate embeddings in EVAL_MODE.")

    resp = client.embeddings.create(
        model=EMBEDDING_MODEL,
        input=text
    )
    raw = resp.data[0].embedding
    return l2_normalize(raw)


# ---------------------------------------------------------
# Load KB Files
# ---------------------------------------------------------
def load_kb():
    with open(CANONICAL_FAQ_PATH, "r", encoding="utf-8") as f:
        canonical = json.load(f)

    with open(ALIASES_PATH, "r", encoding="utf-8") as f:
        aliases = json.load(f)

    return canonical, aliases


# ---------------------------------------------------------
# Generate Embeddings (Canonical + Skeleton Aliases)
# ---------------------------------------------------------
def generate_embeddings():
    canonical, aliases = load_kb()

    output: List[Dict] = []

    print("\n🔄 Generating embeddings...\n")

    # -----------------------------------------------------
    # 1. Embed canonical questions (always high-signal)
    # -----------------------------------------------------
    for faq_key, data in canonical.items():
        question = data["question"]

        print(f"📌 Embedding canonical FAQ: {faq_key}")

        emb = embed(question)

        output.append({
            "faq_key": faq_key,
            "text": question,
            "embedding": emb
        })

    # -----------------------------------------------------
    # 2. Embed skeleton aliases (≤ 4 words)
    # -----------------------------------------------------
    for faq_key, data in aliases.items():
        # FIX: Get canonical question from canonical_faqs.json (single source of truth)
        canonical_entry = canonical.get(faq_key)
        
        if not canonical_entry:
            print(f"⚠️  Warning: No canonical FAQ found for '{faq_key}', skipping aliases")
            continue
        
        canonical_q = canonical_entry["question"]
        alias_list = data.get("aliases", [])

        # Get skeleton variants (best practice: ≤ 4 words)
        skeletons = [a for a in alias_list if len(a.split()) <= 4]

        # Always include normalized canonical question
        skeletons.append(canonical_q.lower())

        # Deduplicate
        skeletons = list(set(skeletons))

        for s in skeletons:
            print(f"  ↳ Embedding alias: '{s}' for {faq_key}")
            emb = embed(s)

            output.append({
                "faq_key": faq_key,
                "text": s,
                "embedding": emb
            })

    # -----------------------------------------------------
    # Save embeddings
    # -----------------------------------------------------
    os.makedirs(OUTPUT_PATH.parent, exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)

    print(f"\n✅ Embeddings saved → {OUTPUT_PATH}")
    print(f"📌 Total vectors: {len(output)}")


# ---------------------------------------------------------
# Main Entrypoint
# ---------------------------------------------------------
if __name__ == "__main__":
    generate_embeddings()
