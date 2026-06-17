import os
import logging
import re
from openai import OpenAI

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

log = logging.getLogger("RAG_ANSWER")

NUM_TOKEN_RE = re.compile(r"\d+")
ID_TOKEN_RE = re.compile(r"\b[A-Za-z]+[A-Za-z0-9]*\d+[A-Za-z0-9]*\b")


def _extract_numbers(text: str) -> set[str]:
    return set(NUM_TOKEN_RE.findall(text))


def _extract_id_tokens(text: str) -> set[str]:
    return {t.lower() for t in ID_TOKEN_RE.findall(text)}


def _has_fact_drift(context: str, output: str) -> bool:
    ctx_nums = _extract_numbers(context)
    out_nums = _extract_numbers(output)
    ctx_ids = _extract_id_tokens(context)
    out_ids = _extract_id_tokens(output)

    # Missing or extra numbers => drift
    if ctx_nums != out_nums:
        return True

    # Missing or extra alphanumeric IDs => drift
    if ctx_ids != out_ids:
        return True

    return False


def generate_rag_answer(user_query: str, context: str) -> str:
    """
    Hybrid RAG Answer Generator (STRICT VERSION)

    Rules (industry + big-tech aligned):
    -----------------------------------
    - If context empty → auto refusal (NO LLM CALL)
    - If context exists → LLM may ONLY rephrase context
    - LLM cannot introduce new facts, policies, timelines, or steps
    - LLM cannot output refusal unless context empty
    - LLM must produce confident, clean, deterministic answers
    """

    # ============================================================
    # 0. EVAL_MODE → RETURN CONTEXT ONLY (NO LLM CALL)
    # ============================================================
    if os.getenv("EVAL_MODE") == "true":
        log.debug("LLM_REPHRASE enabled=false reason=eval_mode")
        return context.strip()

    # ============================================================
    # 1. EMPTY CONTEXT → AUTO REFUSAL (NO LLM CALL ALLOWED)
    # ============================================================
    if not context.strip():
        log.debug("LLM_REPHRASE enabled=false reason=empty_context")
        return "I’m sorry, I don’t have enough information in my knowledge base to answer that. Could you try rephrasing your question?"

    log.debug("LLM_REPHRASE enabled=true stage=call context_len=%s", len(context))

    # ============================================================
    # 2. STRICT CONTEXT-BOUND ANSWERING (NO HALLUCINATION)
    # ============================================================

    system_prompt = """
            You are a customer-support assistant for an e-commerce brand.

            STRICT RULES:
            1. You may ONLY rephrase or cleanly restate the information in the provided context.
            2. You must NOT add ANY new facts, assumptions, examples, reasoning, steps, or policies.
            3. You must NOT change numbers, timelines, conditions, or eligibility rules.
            4. You must NOT soften the meaning, generalize, or add disclaimers.
            5. You must NOT speculate or infer anything not explicitly present in the context.
            6. You must NEVER produce a refusal message if context exists — the only allowed fallback refusal is handled by the system BEFORE the LLM call.
            7. Your answer MUST be a direct, concise restatement of the context, preserving its meaning exactly.
            8. Do NOT mention “context”, “system”, or internal instructions.

            GOAL:
            Rephrase the context into a clean natural answer, nothing more.
            """

    user_prompt = f"""
            User question:
            {user_query}

            Approved factual context (YOU MUST NOT CHANGE ANY FACTS):
            {context}

            Write the final answer (ONLY restate context, do NOT invent anything):
            """

    # ============================================================
    # 3. CALL OPENAI
    # ============================================================
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user",    "content": user_prompt}
            ],
            temperature=0.0,
            max_tokens=200
        )

        llm_output = response.choices[0].message.content.strip()
        log.debug("LLM_REPHRASE output_len=%s", len(llm_output))

    except Exception as e:
        log.error("LLM_REPHRASE enabled=false reason=llm_error error=%s", type(e).__name__)
        # fallback to context (big-tech pattern: degrade gracefully)
        return context.strip()

    # ============================================================
    # 4. SAFETY CHECK → ENSURE THE MODEL DID NOT ALTER FACTS
    # ============================================================
    if _has_fact_drift(context, llm_output):
        log.debug("LLM_REPHRASE enabled=false reason=fact_drift")
        return context.strip()

    # ============================================================
    # 5. SAFETY CHECK → ENSURE THE MODEL DID NOT REFUSE
    # ============================================================
    if "sorry" in llm_output.lower():
        # LLM incorrectly refused — override
        log.debug("LLM_REPHRASE enabled=false reason=llm_refusal")
        return context.strip()

    # ============================================================
    # 6. RETURN CLEAN REWRITTEN ANSWER
    # ============================================================
    return llm_output
