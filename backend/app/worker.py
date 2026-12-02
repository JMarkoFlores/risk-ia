"""Background worker for periodic monitoring, overdue alerts and scheduled tasks."""
import time
import logging
from datetime import datetime, timedelta, timezone
from sqlalchemy import text
from app.database import SessionLocal, engine
from app.models.treatment import RiskTreatment
from app.models.user import Session as UserSession
from app.services.webhook_service import trigger_n8n_webhook

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] Worker: %(message)s")
logger = logging.getLogger("RiskIA-Worker")


def wait_for_db():
    """Wait for database availability before running monitoring cycles."""
    logger.info("Worker: Verificando disponibilidad de la base de datos...")
    for attempt in range(1, 31):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
                logger.info("Worker: Conexión con base de datos establecida.")
                return True
        except Exception as e:
            logger.info(f"Worker: Esperando base de datos (intento {attempt}/30)...")
            time.sleep(2)
    logger.warning("Worker: Tiempo de espera de base de datos agotado, intentando iniciar...")
    return False


def run_monitoring_cycle():
    """Execute scheduled check for overdue treatments, reminders and session maintenance."""
    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        logger.info(f"Running periodic risk monitoring cycle at {now.isoformat()}")

        # 1. Check for overdue treatments
        overdue_list = (
            db.query(RiskTreatment)
            .filter(
                RiskTreatment.status.in_(["Planificado", "En Progreso"]),
                RiskTreatment.due_date < now
            )
            .all()
        )
        for t in overdue_list:
            t.status = "Vencido"
            db.commit()
            logger.warning(f"Treatment {t.id} for risk {t.risk.code if t.risk else 'N/A'} is overdue! Triggering alert.")
            # Trigger alert non-blocking
            try:
                import asyncio
                asyncio.run(trigger_n8n_webhook("TREATMENT_OVERDUE_ALERT", {
                    "treatment_id": t.id,
                    "risk_code": t.risk.code if t.risk else "N/A",
                    "title": t.title,
                    "due_date": t.due_date.isoformat(),
                    "progress_percent": t.progress_percent
                }))
            except Exception as e:
                logger.error(f"Failed to trigger overdue webhook: {str(e)}")

        # 2. Check for upcoming treatments due in 3 days
        upcoming_window = now + timedelta(days=3)
        upcoming_list = (
            db.query(RiskTreatment)
            .filter(
                RiskTreatment.status.in_(["Planificado", "En Progreso"]),
                RiskTreatment.due_date >= now,
                RiskTreatment.due_date <= upcoming_window
            )
            .all()
        )
        for t in upcoming_list:
            logger.info(f"Treatment {t.id} ({t.title}) due soon ({t.due_date.strftime('%Y-%m-%d')}).")

        # 3. Cleanup expired sessions
        expired_sessions = db.query(UserSession).filter(UserSession.expires_at < now, UserSession.is_revoked == False).all()
        for s in expired_sessions:
            s.is_revoked = True
        db.commit()

    except Exception as e:
        logger.error(f"Error during worker monitoring cycle: {str(e)}")
        db.rollback()
    finally:
        db.close()


def main():
    logger.info("RiskIA Background Worker started successfully.")
    wait_for_db()
    # Give backend a moment to finish creating tables if needed
    time.sleep(3)
    while True:
        try:
            run_monitoring_cycle()
        except Exception as e:
            logger.error(f"Worker cycle exception: {str(e)}")
        time.sleep(60)


if __name__ == "__main__":
    main()
