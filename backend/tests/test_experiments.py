"""Scientific Research and Experimentation Tests."""
import pytest


def test_scientific_benchmark_execution(client, analista_token):
    """
    Test running a scientific benchmark experiment:
    Verifies calculation of Cohen's Weighted Kappa, MAE for Probability/Impact,
    and ensures data is explicitly labeled as synthetic.
    """
    headers = {"Authorization": f"Bearer {analista_token}"}
    payload = {
        "code": "EXP-TEST-002",
        "title": "Experimento de Prueba Automatizada",
        "objective": "Verificar consistencia y cálculo estadístico de métricas de investigación",
        "model_used": "gpt-4o",
        "sample_count": 20
    }
    resp = client.post("/api/experiments/benchmark", json=payload, headers=headers)
    assert resp.status_code == 200
    exp_data = resp.json()
    assert exp_data["code"] == "EXP-TEST-002"
    assert exp_data["is_synthetic_dataset"] is True
    assert exp_data["weighted_kappa"] is not None
    assert exp_data["mae_probability"] is not None
    assert exp_data["mae_impact"] is not None
    assert exp_data["concordance_rate"] >= 50.0

    exp_id = exp_data["id"]

    # Test CSV export
    csv_resp = client.get(f"/api/experiments/{exp_id}/export-csv", headers=headers)
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
    assert "case_id,scenario,ai_prob" in csv_resp.text
