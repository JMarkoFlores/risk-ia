"""Automated tests for Catalogs CRUD, Sequential AI Assessment & Human Validation Workflow."""
import pytest
from fastapi.testclient import TestClient


def test_catalogs_threat_crud(client: TestClient, admin_token: str):
    headers = {"Authorization": f"Bearer {admin_token}"}

    # 1. Create Threat
    threat_data = {
        "code": "AMN-TEST-001",
        "name": "Ataque de Ransomware Avanzado",
        "description": "Cifrado de datos en servidores de archivos críticos",
        "source_type": "Humana / Externa",
        "identification_source": "CISA KEV",
        "is_active": True
    }
    resp = client.post("/api/catalogs/threats", json=threat_data, headers=headers)
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["code"] == "AMN-TEST-001"
    assert data["name"] == threat_data["name"]
    assert data["is_active"] is True
    threat_id = data["id"]

    # 2. Get Threat Detail
    resp_get = client.get(f"/api/catalogs/threats/{threat_id}", headers=headers)
    assert resp_get.status_code == 200
    assert resp_get.json()["id"] == threat_id

    # 3. Update Threat
    update_data = {
        "name": "Ataque de Ransomware Corporativo Actualizado",
        "source_type": "Tecnológica"
    }
    resp_put = client.put(f"/api/catalogs/threats/{threat_id}", json=update_data, headers=headers)
    assert resp_put.status_code == 200
    assert resp_put.json()["name"] == update_data["name"]
    assert resp_put.json()["source_type"] == "Tecnológica"

    # 4. Toggle Threat Status
    resp_toggle = client.patch(f"/api/catalogs/threats/{threat_id}/toggle-status", headers=headers)
    assert resp_toggle.status_code == 200
    assert resp_toggle.json()["is_active"] is False

    # Toggle back to active
    resp_toggle2 = client.patch(f"/api/catalogs/threats/{threat_id}/toggle-status", headers=headers)
    assert resp_toggle2.status_code == 200
    assert resp_toggle2.json()["is_active"] is True

    # 5. Filter threats
    resp_list = client.get("/api/catalogs/threats?search=Ransomware", headers=headers)
    assert resp_list.status_code == 200
    assert len(resp_list.json()) >= 1


def test_catalogs_vulnerability_crud(client: TestClient, admin_token: str):
    headers = {"Authorization": f"Bearer {admin_token}"}

    # 1. Create Vulnerability
    vuln_data = {
        "code": "VULN-TEST-001",
        "name": "Ejecución Remota de Código en Web Server",
        "description": "Falla de validación en parser HTTP",
        "severity_level": "Crítica",
        "cve_cwe_reference": "CVE-2026-9999",
        "identification_source": "NIST NVD",
        "is_active": True
    }
    resp = client.post("/api/catalogs/vulnerabilities", json=vuln_data, headers=headers)
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["code"] == "VULN-TEST-001"
    vuln_id = data["id"]

    # 2. Get Detail
    resp_get = client.get(f"/api/catalogs/vulnerabilities/{vuln_id}", headers=headers)
    assert resp_get.status_code == 200

    # 3. Update Vulnerability
    resp_put = client.put(f"/api/catalogs/vulnerabilities/{vuln_id}", json={"severity_level": "Alta"}, headers=headers)
    assert resp_put.status_code == 200
    assert resp_put.json()["severity_level"] == "Alta"

    # 4. Toggle Status
    resp_toggle = client.patch(f"/api/catalogs/vulnerabilities/{vuln_id}/toggle-status", headers=headers)
    assert resp_toggle.status_code == 200
    assert resp_toggle.json()["is_active"] is False


def test_catalogs_control_crud(client: TestClient, admin_token: str):
    headers = {"Authorization": f"Bearer {admin_token}"}

    # 1. Create Custom Control
    ctrl_data = {
        "code": "CTRL-CUSTOM-001",
        "name": "Monitoreo Continuo EDR con Aislamiento Automático",
        "control_type": "Detectivo",
        "iso_standard": "Personalizado / SOC Interno",
        "normative_reference": "NIST CSF DE.CM-1",
        "objective": "Detectar anomalías en memoria y aislar el endpoint en menos de 60 segundos",
        "responsible": "SOC Tier 2",
        "description": "Reglas de telemetría y respuesta automatizada de agentes",
        "is_custom": True,
        "is_active": True
    }
    resp = client.post("/api/catalogs/controls", json=ctrl_data, headers=headers)
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["code"] == "CTRL-CUSTOM-001"
    assert data["is_custom"] is True
    ctrl_id = data["id"]

    # 2. Update Control
    resp_put = client.put(f"/api/catalogs/controls/{ctrl_id}", json={"control_type": "Correctivo"}, headers=headers)
    assert resp_put.status_code == 200
    assert resp_put.json()["control_type"] == "Correctivo"

    # 3. Toggle Control
    resp_toggle = client.patch(f"/api/catalogs/controls/{ctrl_id}/toggle-status", headers=headers)
    assert resp_toggle.status_code == 200
    assert resp_toggle.json()["is_active"] is False


def test_ai_status_endpoint(client: TestClient, admin_token: str):
    headers = {"Authorization": f"Bearer {admin_token}"}
    resp = client.get("/api/assessments/ai-status", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "status_label" in data
    assert "is_real_inference" in data
    assert "mode" in data


def test_ai_assessments_centralized_list(client: TestClient, admin_token: str):
    headers = {"Authorization": f"Bearer {admin_token}"}
    resp = client.get("/api/assessments/ai-list", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    # Check required fields of row
    first_row = data[0]
    assert "risk_code" in first_row
    assert "risk_name" in first_row
    assert "inference_status" in first_row
    assert "validation_status" in first_row


def test_human_validation_workflow_and_history(client: TestClient, admin_token: str):
    headers = {"Authorization": f"Bearer {admin_token}"}

    # 1. Create a test risk
    # Get active asset, threat, vulnerability
    assets = client.get("/api/assets", headers=headers).json()
    threats = client.get("/api/catalogs/threats", headers=headers).json()
    vulns = client.get("/api/catalogs/vulnerabilities", headers=headers).json()

    assert len(assets) > 0
    assert len(threats) > 0
    assert len(vulns) > 0

    risk_in = {
        "code": "RSK-VAL-TEST-01",
        "name": "Riesgo de prueba de validación y ciclo",
        "description": "Prueba de ciclo completo IA y validación humana",
        "asset_id": assets[0]["id"],
        "threat_id": threats[0]["id"],
        "vulnerability_id": vulns[0]["id"],
        "scenario": "Escenario de prueba para validación humana",
        "consequences": "Pérdida moderada de confidencialidad",
        "existing_controls": "Firewall perimetral",
        "department": "Tecnología"
    }
    r_resp = client.post("/api/risks", json=risk_in, headers=headers)
    assert r_resp.status_code == 201, r_resp.text
    risk_id = r_resp.json()["id"]

    # 2. Evaluate with AI
    eval_resp = client.post(f"/api/assessments/evaluate-ai/{risk_id}", headers=headers)
    assert eval_resp.status_code == 200, eval_resp.text
    eval_data = eval_resp.json()
    assessment_id = eval_data["assessment_id"]
    ai_prob = eval_data["estimated_probability"]
    ai_impact = eval_data["estimated_impact"]
    assert eval_data["calculated_score"] == ai_prob * ai_impact

    # 3. Check Pending Validations contains this assessment
    pending_resp = client.get("/api/assessments/validations/pending", headers=headers)
    assert pending_resp.status_code == 200
    pending_ids = [p["assessment_id"] for p in pending_resp.json()]
    assert assessment_id in pending_ids

    # 4. Start Review
    rev_resp = client.post(f"/api/assessments/start-review/{assessment_id}", headers=headers)
    assert rev_resp.status_code == 200
    assert rev_resp.json()["validation_status"] == "EN_REVISION"

    # 5. Modify and Approve
    mod_val = {
        "decision": "MODIFICADA_Y_APROBADA",
        "validated_probability": 2,
        "validated_impact": 4,
        "modification_reason": "Se cuenta con WAF actualizado y controles compensatorios",
        "suggested_treatment": "Mitigar",
        "duration_seconds": 45
    }
    val_resp = client.post(f"/api/assessments/validate/{assessment_id}", json=mod_val, headers=headers)
    assert val_resp.status_code == 200, val_resp.text
    val_data = val_resp.json()
    assert val_data["decision"] == "MODIFICADA_Y_APROBADA"
    assert val_data["validated_score"] == 8
    assert val_data["is_modified"] is True

    # 6. Check History: The assessment MUST STILL BE VISIBLE in history!
    hist_resp = client.get("/api/assessments/validations/history", headers=headers)
    assert hist_resp.status_code == 200
    hist_items = [h for h in hist_resp.json() if h["assessment_id"] == assessment_id]
    assert len(hist_items) == 1
    assert hist_items[0]["validation_status"] == "MODIFICADA_Y_APROBADA"
    assert hist_items[0]["human_score"] == 8

    # 7. Check Scientific Metrics
    metrics_resp = client.get("/api/assessments/validations/metrics", headers=headers)
    assert metrics_resp.status_code == 200
    m_data = metrics_resp.json()
    assert m_data["total_evaluations"] >= 1
    assert m_data["total_approved"] + m_data["total_modified"] >= 1
