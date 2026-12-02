"""Webhook service for resilient n8n workflow triggers and cybersecurity event automation."""
import logging
import httpx
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session

from app.config import settings
from app.models.n8n_event import N8nEvent

logger = logging.getLogger(__name__)


async def trigger_n8n_webhook(
    event_type: str,
    payload: Dict[str, Any],
    webhook_endpoint: Optional[str] = None,
    db: Optional[Session] = None
) -> bool:
    """
    Trigger n8n webhook with authenticated headers, idempotency tracking, and fallback logging.
    Supported event types:
      - Standard: risk.created, risk.ai_assessment_started, risk.ai_assessment_completed,
                  risk.ai_assessment_failed, risk.validation_pending, risk.validation_approved,
                  risk.validation_modified, risk.validation_rejected, risk.reevaluation_requested
      - Legacy: CRITICAL_RISK_ALERT, PENDING_VALIDATION_NOTIFICATION, ASSIGN_OWNER,
                TREATMENT_DUE_REMINDER, TREATMENT_OVERDUE_ALERT, PERIODIC_EXECUTIVE_SUMMARY
    """
    event_clean = event_type.strip()
    
    # Map legacy event names to their exact n8n workflow paths if applicable
    legacy_map = {
        "CRITICAL_RISK_ALERT": "critical_risk_alert",
        "PENDING_VALIDATION_NOTIFICATION": "pending_validation_notification",
        "ASSIGN_OWNER": "assign_owner_notification",
        "TREATMENT_DUE_REMINDER": "treatment_due_reminder",
        "TREATMENT_OVERDUE_ALERT": "treatment_overdue_alert",
        "PERIODIC_EXECUTIVE_SUMMARY": "periodic_executive_summary"
    }

    subpath = legacy_map.get(event_clean, event_clean.replace(".", "_").lower())
    url = webhook_endpoint or f"{settings.N8N_WEBHOOK_URL}/{subpath}"

    headers = {
        "X-RiskIA-Secret": settings.N8N_WEBHOOK_SECRET,
        "X-Event-Type": event_clean,
        "Content-Type": "application/json"
    }

    # Record event in PostgreSQL n8n_events table if db session provided
    event_record = None
    if db:
        try:
            event_record = N8nEvent(
                event_type=event_clean,
                payload_json=payload,
                status="PENDING"
            )
            db.add(event_record)
            db.commit()
            db.refresh(event_record)
        except Exception as ex:
            logger.warning(f"Could not log n8n event record to DB: {str(ex)}")

    success = False
    error_msg = None

    try:
        async with httpx.AsyncClient(timeout=4.0) as client:
            resp = await client.post(url, json=payload, headers=headers)
            if resp.status_code in [200, 201, 204]:
                logger.info(f"Successfully triggered n8n webhook for event: {event_clean}")
                success = True
            else:
                error_msg = f"HTTP {resp.status_code}: {resp.text[:200]}"
                logger.warning(f"n8n webhook responded with status {resp.status_code} for {event_clean}")
    except Exception as e:
        error_msg = str(e)
        # Non-blocking: n8n may be running in another container or offline
        logger.info(f"Notice: n8n webhook dispatch for '{event_clean}': {error_msg}")

    # Update event record status in DB
    if db and event_record:
        try:
            if success:
                event_record.status = "DELIVERED"
                event_record.delivered_at = datetime.now(timezone.utc)
            else:
                event_record.status = "PENDING"
                event_record.error_message = error_msg
                event_record.retry_count = (event_record.retry_count or 0) + 1
            db.commit()
        except Exception as ex:
            logger.warning(f"Could not update n8n event record status: {str(ex)}")

    return success
