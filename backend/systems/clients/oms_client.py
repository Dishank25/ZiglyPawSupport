import os
import logging

USE_MOCKS = os.getenv("USE_MOCKS", "true").lower() == "true"
TIMEOUT_S = float(os.getenv("OMS_TIMEOUT_S", "5"))
RETRY_MAX = int(os.getenv("OMS_RETRY_MAX", "2"))
RETRY_BACKOFF_S = float(os.getenv("OMS_RETRY_BACKOFF_S", "0.5"))
log = logging.getLogger("OMS_CLIENT")


def _call_real_api(operation: str) -> str:
    log.info("oms_call op=%s mock=%s", operation, USE_MOCKS)
    raise NotImplementedError(
        f"OMS API client not configured for {operation}. "
        f"Implement HTTP call with timeout={TIMEOUT_S}s and "
        f"retry_max={RETRY_MAX}, backoff={RETRY_BACKOFF_S}s."
    )


def get_order_status(order_id: str) -> str:
    log.info("oms_call op=get_order_status mock=%s order_id=%s", USE_MOCKS, order_id)
    if USE_MOCKS:
        return (
            f"Order {order_id} is currently being processed and is expected to be "
            "shipped within 1-2 business days. You will receive a tracking number "
            "once the order is dispatched."
        )
    return _call_real_api("get_order_status")


def cancel_order(order_id: str) -> str:
    log.info("oms_call op=cancel_order mock=%s order_id=%s", USE_MOCKS, order_id)
    if USE_MOCKS:
        return (
            f"Order {order_id} has been successfully cancelled. If any payment was "
            "processed, a refund will be initiated within 5-7 business days."
        )
    return _call_real_api("cancel_order")


def get_delivery_time(order_id: str) -> str:
    log.info("oms_call op=get_delivery_time mock=%s order_id=%s", USE_MOCKS, order_id)
    if USE_MOCKS:
        return (
            f"Order {order_id} is scheduled for delivery within 3-5 business days "
            "from the date of shipment. You can track your order using the tracking "
            "link sent to your email."
        )
    return _call_real_api("get_delivery_time")


def handle_order_delay(order_id: str) -> str:
    log.info("oms_call op=handle_order_delay mock=%s order_id=%s", USE_MOCKS, order_id)
    if USE_MOCKS:
        return (
            f"Order {order_id} has experienced a delay due to high demand. Our team "
            "is working to expedite your delivery. Expected arrival: within 2-3 "
            "additional business days. We apologize for the inconvenience."
        )
    return _call_real_api("handle_order_delay")


def initiate_return(order_id: str) -> str:
    log.info("oms_call op=initiate_return mock=%s order_id=%s", USE_MOCKS, order_id)
    if USE_MOCKS:
        return (
            f"Return request for order {order_id} has been initiated. Please pack "
            "the item in its original packaging and our courier partner will contact "
            "you within 24-48 hours to schedule a pickup."
        )
    return _call_real_api("initiate_return")


def get_refund_status(order_id: str) -> str:
    log.info("oms_call op=get_refund_status mock=%s order_id=%s", USE_MOCKS, order_id)
    if USE_MOCKS:
        return (
            f"Refund for order {order_id} is currently being processed. Once "
            "approved, the amount will be credited to your original payment method "
            "within 5-7 business days."
        )
    return _call_real_api("get_refund_status")
