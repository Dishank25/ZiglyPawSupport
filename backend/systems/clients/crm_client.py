import os
import logging

USE_MOCKS = os.getenv("USE_MOCKS", "true").lower() == "true"
TIMEOUT_S = float(os.getenv("CRM_TIMEOUT_S", "5"))
RETRY_MAX = int(os.getenv("CRM_RETRY_MAX", "2"))
RETRY_BACKOFF_S = float(os.getenv("CRM_RETRY_BACKOFF_S", "0.5"))
log = logging.getLogger("CRM_CLIENT")


def _call_real_api(operation: str) -> str:
    log.info("crm_call op=%s mock=%s", operation, USE_MOCKS)
    raise NotImplementedError(
        f"CRM API client not configured for {operation}. "
        f"Implement HTTP call with timeout={TIMEOUT_S}s and "
        f"retry_max={RETRY_MAX}, backoff={RETRY_BACKOFF_S}s."
    )


def raise_complaint(order_id: str) -> str:
    log.info("crm_call op=raise_complaint mock=%s order_id=%s", USE_MOCKS, order_id)
    if USE_MOCKS:
        ticket_id = f"TKT{order_id[-4:]}" if order_id else "TKT0000"
        return (
            f"Your complaint has been registered with ticket number {ticket_id}. "
            "Our customer support team will contact you within 24 hours to resolve "
            "your issue. You can track the status using this ticket number."
        )
    return _call_real_api("raise_complaint")
