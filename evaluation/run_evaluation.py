# evaluation/run_evaluation.py

import json
import argparse
import os
from backend.rag.rag_service import answer_with_rag
from backend.rag.l1_router import l1_router


# ============================================================
# Test suite loader
# ============================================================

def load_test_suite(path: str):
    """
    Load test suite JSON and return list of test cases.
    """
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if not isinstance(data, dict):
        raise ValueError("Test suite must be a JSON object")

    if "tests" not in data:
        raise ValueError("Test suite missing 'tests' key")

    if not isinstance(data["tests"], list):
        raise ValueError("'tests' must be a list")

    return data["tests"]


# ============================================================
# Output normalization
# ============================================================

def classify_output(response):
    """
    Normalize rag_service output into evaluation labels.
    """
    if response is None:
        return "REFUSAL", None

    if isinstance(response, dict):
        rtype = response.get("type")
        faq_key = response.get("faq_key")
        source = response.get("source")

        if rtype in {"CLARIFY", "GREETING"}:
            return rtype, None, source

        if rtype in {"ANSWER", "REFUSAL", "SLOT_REQUEST", "SYSTEM_RESPONSE"}:
            return rtype, faq_key, source

        return "REFUSAL", None, source

    if isinstance(response, str):
        # Raw string implies ANSWER
        return "ANSWER", None, None

    return "REFUSAL", None, None


# ============================================================
# Core evaluation runner
# ============================================================

def run_suite(
    test_file: str,
    mode: str,
    strict: bool = False,
    hybrid: bool = False,
    pure_l2: bool = False,
):
    """
    Run evaluation suite.

    Args:
        test_file: Path to test JSON
        mode: 'l1' or 'l2'
        strict: Strict FAQ key validation (L1 only)
        hybrid: Hybrid evaluation (L2 allows L1 answers)
    """
    tests = load_test_suite(test_file)

    # ----------------------------------------------------
    # Evaluation Flag Control (industry-standard)
    # ----------------------------------------------------
    # Make evals deterministic and independent from .env.
    os.environ["EVAL_MODE"] = "true"
    os.environ["INTENT_MODE"] = "DEMO"

    if mode.lower() == "l1":
        os.environ["L2_ENABLED"] = "false"
        os.environ["EVAL_PURE_L2"] = "false"
    elif mode.lower() == "l2":
        os.environ["L2_ENABLED"] = "true"
        os.environ["EVAL_PURE_L2"] = "true" if pure_l2 else "false"

    passed = 0
    failed = 0
    failures = []

    for test in tests:
        test_id = test["id"]
        question = test["user_input"]
        expected_type = test.get("expected_L1")
        expected_faq = test.get("expected_faq_key")

        print(f"\n[EVAL] Testing: {test_id}")
        print(f"[EVAL] Query: '{question}'")

        # ----------------------------------------------------
        # STRICT L1 MODE (bypass rag_service)
        # ----------------------------------------------------
        if mode.lower() == "l1" and strict:
            l1_result = l1_router(question)

            if l1_result:
                predicted_type = "ANSWER"
                predicted_faq = l1_result.get("faq_key")
                predicted_source = "L1"
            else:
                predicted_type = "REFUSAL"
                predicted_faq = None
                predicted_source = "REFUSAL"

        else:
            response = answer_with_rag(question)
            predicted_type, predicted_faq, predicted_source = classify_output(response)

        # ----------------------------------------------------
        # ASSERTION LOGIC
        # ----------------------------------------------------
        if mode.lower() == "l1":
            # Type match
            type_match = (predicted_type == expected_type)

            # FAQ key validation (strict only)
            if strict and expected_faq is not None:
                faq_match = (predicted_faq == expected_faq)
            else:
                faq_match = True

            success = type_match and faq_match

        elif mode.lower() == "l2":
            expected_type = test.get("expected_type")
            expected_source = test.get("expected_source")

            type_match = (predicted_type == expected_type) if expected_type else True
            source_match = (predicted_source == expected_source) if expected_source else True

            if hybrid:
                # HYBRID MODE: enforce expected_type/source when present
                success = type_match and source_match
            else:
                # PURE L2 MODE: enforce expected_type/source when present
                success = type_match and source_match

        else:
            raise ValueError(f"Unknown mode: {mode}")

        # ----------------------------------------------------
        # REPORTING
        # ----------------------------------------------------
        if success:
            print(f"✅ Test {test_id}: PASS")
            passed += 1
        else:
            print(f"❌ Test {test_id}: FAIL")
            print(f"   Expected Type: {expected_type}")
            print(f"   Predicted Type: {predicted_type}")
            if mode.lower() == "l2":
                print(f"   Expected Source: {test.get('expected_source')}")
                print(f"   Predicted Source: {predicted_source}")

            if strict and expected_faq is not None:
                print(f"   Expected FAQ: {expected_faq}")
                print(f"   Predicted FAQ: {predicted_faq}")

            failed += 1
            failures.append({
                "test_id": test_id,
                "query": question,
                "expected_type": expected_type,
                "predicted_type": predicted_type,
                "expected_faq": expected_faq,
                "predicted_faq": predicted_faq,
                "expected_source": test.get("expected_source"),
                "predicted_source": predicted_source
            })

        print("-" * 50)

    return passed, failed, failures


# ============================================================
# CLI Entrypoint
# ============================================================

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--mode",
        choices=["l1", "l2"],
        required=True,
        help="Evaluation mode",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Enable strict FAQ key validation (L1 only)",
    )
    parser.add_argument(
        "--hybrid",
        action="store_true",
        help="Enable hybrid L2 evaluation (allow L1 answers)",
    )
    parser.add_argument(
        "--pure_l2",
        action="store_true",
        help="Bypass L1 and force L2 routing during evaluation (L2 only)",
    )
    args = parser.parse_args()

    if args.pure_l2 and args.mode != "l2":
        raise ValueError("--pure_l2 can only be used with --mode l2")

    # --------------------------------------------------------
    # Test suite selection + forced pure L2 for v2
    # --------------------------------------------------------
    if args.mode == "l1":
        suite = (
            "evaluation/test_cases_v1_strict.json"
            if args.strict
            else "evaluation/test_cases_v1.json"
        )
    else:
        suite = (
            "evaluation/test_cases_v2_hybrid.json"
            if args.hybrid
            else "evaluation/test_cases_v2.json"
        )
        # Force pure L2 for v2 (non-hybrid) so L1 answers never pass silently.
        if args.hybrid:
            args.pure_l2 = False
        else:
            args.pure_l2 = True

    print(f"\n🔍 Running Evaluation Suite → {suite}")
    print(f"Mode: {args.mode.upper()}")
    print(f"Strict: {args.strict}")
    print(f"Hybrid: {args.hybrid}\n")
    if args.mode == "l2":
        forced_note = " (forced for v2)" if not args.hybrid else ""
        print(f"Pure L2: {args.pure_l2}{forced_note}\n")

    passed, failed, failures = run_suite(
        suite,
        args.mode,
        strict=args.strict,
        hybrid=args.hybrid,
        pure_l2=args.pure_l2,
    )

    print("\n" + "=" * 60)
    print(f"Suite: {suite}")
    print("=" * 60)
    print(f"✅ Passed: {passed}")
    print(f"❌ Failed: {failed}")
    print(f"📊 Total : {passed + failed}")

    if failed > 0:
        print("\n" + "=" * 60)
        print("FAILURE DETAILS")
        print("=" * 60)
        for f in failures:
            print(f"\n❌ {f['test_id']}")
            print(f"   Query: {f['query']}")
            print(f"   Expected: {f['expected_faq']} ({f['expected_type']})")
            print(f"   Got: {f['predicted_faq']} ({f['predicted_type']})")
            if f.get("expected_source") or f.get("predicted_source"):
                print(f"   Expected Source: {f.get('expected_source')}")
                print(f"   Predicted Source: {f.get('predicted_source')}")


if __name__ == "__main__":
    main()
