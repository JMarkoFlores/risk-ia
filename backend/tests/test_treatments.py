"""Risk Treatment and Residual Risk Tests."""
import pytest
from datetime import datetime, timedelta, timezone
from app.models.risk import Risk
from app.models.treatment import RiskTreatment


def test_treatment_residual_risk_evaluation(client, analista_token, db_session):
    """Test updating residual risk and calculating deterministic reduction."""
    treatment = db_session.query(RiskTreatment).first()
    headers = {"Authorization": f"Bearer {analista_token}"}

    payload = {
        "residual_probability": 1,
        "residual_impact": 2,
        "residual_justification": "Controles aplicados redujeron drásticamente la probabilidad a nivel 1."
    }
    resp = client.post(f"/api/treatments/{treatment.id}/residual-risk", json=payload, headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["residual_probability"] == 1
    assert data["residual_impact"] == 2
    assert data["residual_score"] == 2
    assert data["residual_level"] == "Bajo"


def test_treatment_progress_logging(client, analista_token, db_session):
    """Test progress milestone logging."""
    treatment = db_session.query(RiskTreatment).first()
    headers = {"Authorization": f"Bearer {analista_token}"}

    payload = {
        "progress_percent": 85,
        "notes": "Avance comprobado en ambiente de staging.",
        "evidence_url": "http://evidence.internal/doc-01.pdf"
    }
    resp = client.post(f"/api/treatments/{treatment.id}/progress", json=payload, headers=headers)
    assert resp.status_code == 200
    assert resp.json()["progress_percent"] == 85
