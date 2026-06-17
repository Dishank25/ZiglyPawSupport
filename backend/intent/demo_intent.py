def detect_intent_demo(message: str) -> str:
    text = message.lower()

    if "cancel after" in text or "after shipping" in text or "after shipment" in text:
        return "CANCEL_AFTER_SHIP"

    if any(word in text for word in ["cancel", "cancellation"]):
        return "ORDER_CANCELLATION"

    if any(word in text for word in ["return", "refund", "exchange", "policy"]):
        return "RETURN_REQUEST"

    if any(word in text for word in ["refund status", "refund pending", "refund for order"]):
        return "REFUND_STATUS"

    if any(word in text for word in ["payment status", "payment", "transaction"]):
        return "PAYMENT_STATUS"

    if any(word in text for word in ["delivery time", "shipping time", "delivery duration"]):
        return "DELIVERY_TIME"

    if any(word in text for word in ["stock", "availability", "in stock", "restock", "product name"]):
        return "INVENTORY_CHECK"

    if any(word in text for word in ["order", "delivery", "track", "delayed"]):
        return "ORDER_STATUS"

    if any(word in text for word in ["complaint", "issue", "problem", "frustrated"]):
        return "COMPLAINT"

    return "OUT_OF_SCOPE"
