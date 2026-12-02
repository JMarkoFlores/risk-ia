"""Integration tests for .h5 Model consumption and Motor API sync endpoints."""
from app.models.risk import Risk


def test_h5_status_and_reload_endpoints(client, analista_token, db_session):
    headers = {"Authorization": f"Bearer {analista_token}"}

    # 1. Check /api/assessments/h5-status
    resp = client.get("/api/assessments/h5-status")
    assert resp.status_code == 200
    data = resp.json()
    assert "h5_loaded" in data
    assert "h5_path" in data
    assert "motor_connected" in data

    # 2. Check /api/assessments/ai-status exposes h5 fields
    ai_st = client.get("/api/assessments/ai-status", headers=headers)
    assert ai_st.status_code == 200
    ai_json = ai_st.json()
    assert "h5_model_loaded" in ai_json
    assert "motor_connected" in ai_json

    # 3. Check /api/assessments/h5-reload
    rel = client.post("/api/assessments/h5-reload")
    assert rel.status_code == 200
    assert "reloaded" in rel.json()

    # 4. Evaluate risk with deterministic score invariant (works with .h5 if loaded or fallback)
    risk = db_session.query(Risk).filter(Risk.code == "RSK-001").first()
    eval_resp = client.post(f"/api/assessments/evaluate-ai/{risk.id}?provider=h5_model", headers=headers)
    assert eval_resp.status_code == 200
    eval_json = eval_resp.json()
    assert eval_json["calculated_score"] == eval_json["estimated_probability"] * eval_json["estimated_impact"]
    assert eval_json["needs_human_review"] is True
