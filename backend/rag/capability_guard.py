import json
import os

_CAPABILITIES = None


def _load_capabilities():
    global _CAPABILITIES
    if _CAPABILITIES is not None:
        return

    base_dir = os.path.dirname(os.path.dirname(__file__))
    path = os.path.join(base_dir, "kb", "faq_capabilities.json")

    with open(path, "r", encoding="utf-8") as f:
        _CAPABILITIES = json.load(f)


def determine_capability(
    intent: str) -> str:
    """
    Capability is permission ONLY.
    Flow is handled by rag_service.
    """
    if not intent:
        return "L3"

    _load_capabilities()
    return _CAPABILITIES.get(intent, "L3")
