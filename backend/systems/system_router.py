# backend/systems/system_router.py

import json
import os

from backend.systems.clients import crm_client, oms_client, payments_client, wms_client

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "kb"))


def load_json(filename):
    """Load JSON file from kb/ directory"""
    path = os.path.join(BASE_DIR, filename)
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        # Fail safe: allow service to start, L2 will refuse if slots missing.
        return {}


# Load intent configuration
INTENT_SLOTS = load_json("intent_slots.json")

# ============================================================
# HANDLER REGISTRY (SAFE, EXPLICIT)
# ============================================================
HANDLERS = {}  # NOTE: explicit mapping avoids unsafe dynamic handler calls


def route_system_intent(intent: str, slots: dict) -> str:
    """
    Route intent to appropriate system and return response.
    
    This is the L2 layer - handles transactional queries requiring
    real-time data from OMS, WMS, CRM, POS systems.
    
    Args:
        intent: Classified intent (e.g., "order_status")
        slots: Collected slot values (e.g., {"order_id": "12345"})
    
    Returns:
        str: System response to be passed to RAG answer generator
        
    Raises:
        None - always returns a response (success or error message)
    """
    
    # ========================================================
    # VALIDATION: Check if intent has slot requirements
    # ========================================================
    slot_config = INTENT_SLOTS.get(intent)
    
    if not slot_config:
        # Intent doesn't require system integration
        return f"I can help with {intent.replace('_', ' ')}, but I need more information."
    
    required_slots = slot_config.get("required_slots", [])
    
    # Check if all required slots are present
    missing_slots = [s for s in required_slots if s not in slots or not slots[s]]
    
    if missing_slots:
        # This should never happen (rag_service should handle slot prompting)
        # But we include defensive logic
        missing_str = ", ".join(missing_slots)
        return f"I still need the following information: {missing_str}"
    
    # ========================================================
    # SYSTEM ROUTING: Call appropriate backend system
    # ========================================================
    # NOTE: Handler mapping is mandatory; update intent_slots.json if missing.
    handler_name = slot_config.get("handler")
    handler = HANDLERS.get(handler_name) if handler_name else None
    if not handler:
        return (
            f"I understand you need help with {intent.replace('_', ' ')}, "
            "but I'm unable to process this request right now. Please contact customer support."
        )
    try:
        return handler(slots)
    except Exception:
        return (
            f"I understand you need help with {intent.replace('_', ' ')}, "
            "but I'm unable to process this request right now. Please contact customer support."
        )


# ============================================================
# SYSTEM HANDLERS (Adapters)
# ============================================================

def handle_order_status(slots: dict) -> str:
    order_id = slots.get("order_id")
    return oms_client.get_order_status(order_id)


def handle_order_cancellation(slots: dict) -> str:
    order_id = slots.get("order_id")
    return oms_client.cancel_order(order_id)


def handle_delivery_time(slots: dict) -> str:
    order_id = slots.get("order_id")
    return oms_client.get_delivery_time(order_id)


def handle_order_delay(slots: dict) -> str:
    order_id = slots.get("order_id")
    return oms_client.handle_order_delay(order_id)


def handle_return_request(slots: dict) -> str:
    order_id = slots.get("order_id")
    return oms_client.initiate_return(order_id)


def handle_refund_status(slots: dict) -> str:
    order_id = slots.get("order_id")
    return oms_client.get_refund_status(order_id)


def handle_inventory_check(slots: dict) -> str:
    product_name = slots.get("product_name")
    return wms_client.check_inventory(product_name)


def handle_payment_status(slots: dict) -> str:
    order_id = slots.get("order_id")
    return payments_client.get_payment_status(order_id)


def handle_complaint_raise(slots: dict) -> str:
    order_id = slots.get("order_id")
    return crm_client.raise_complaint(order_id)


HANDLERS.update(
    {
        "handle_order_status": handle_order_status,
        "handle_order_cancellation": handle_order_cancellation,
        "handle_delivery_time": handle_delivery_time,
        "handle_order_delay": handle_order_delay,
        "handle_return_request": handle_return_request,
        "handle_refund_status": handle_refund_status,
        "handle_inventory_check": handle_inventory_check,
        "handle_payment_status": handle_payment_status,
        "handle_complaint_raise": handle_complaint_raise,
    }
)
