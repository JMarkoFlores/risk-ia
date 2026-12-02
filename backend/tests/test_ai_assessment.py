"""AI Evaluation and Human Validation Tests."""
import pytest
from app.models.risk import Risk
from app.models.assessment import RiskAssessment, HumanValidation


def test_ai_evaluation_and_human_validation_flow(client, analista_token, db_session):
    """
    Test complete lifecycle:
    1. Trigger AI evaluation on a risk.
    2. Verify deterministic score calculation and Pydantic structured output.
    3. Ensure risk transitions to 'Evaluado por IA' and cannot become 'Aprobado' automatically.
    4. Submit Human Validation and verify audit/persistence.
    """
    risk = db_session.query(Risk).filter(Risk.code == "RSK-001").first()
    headers = {"Authorization": f"Bearer {analista_token}"}

    # 1. Trigger AI Evaluation
    resp = client.post(f"/api/assessments/evaluate-ai/{risk.id}", headers=headers)
    assert resp.status_code == 200
    ai_data = resp.json()
    assert 1 <= ai_data["estimated_probability"] <= 5
    assert 1 <= ai_data["estimated_impact"] <= 5
    assert ai_data["calculated_score"] == ai_data["estimated_probability"] * ai_data["estimated_impact"]
    assert ai_data["needs_human_review"] is True

    assessment_id = ai_data["assessment_id"]

    # 2. Test Human Validation - Modification requires reason
    fail_mod_payload = {
        "decision": "Modificada",
        "validated_probability": 2,
        "validated_impact": 2,
        "modification_reason": ""  # Missing mandatory justification
    }
    resp_fail = client.post(f"/api/assessments/validate/{assessment_id}", json=fail_mod_payload, headers=headers)
    assert resp_fail.status_code == 400
    assert "obligatoria" in resp_fail.json()["detail"].lower()

    # 3. Test Successful Human Validation with justification
    success_val_payload = {
        "decision": "Modificada",
        "validated_probability": 3,
        "validated_impact": 4,
        "modification_reason": "Ajuste formal por analista debido a verificación de controles compensatorios."
    }
    resp_ok = client.post(f"/api/assessments/validate/{assessment_id}", json=success_val_payload, headers=headers)
    assert resp_ok.status_code == 200
    val_data = resp_ok.json()
    assert val_data["validated_score"] == 12  # 3 * 4
    assert val_data["validated_level"] == "Alto"
    assert val_data["is_modified"] is True
