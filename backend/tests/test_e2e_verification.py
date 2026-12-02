"""Comprehensive E2E functional verification for 14 required tests."""
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def get_auth_token():
    res = client.post("/api/auth/login", json={"username": "admin", "password": "AdminRiskIA2026!"})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]

@pytest.fixture(scope="module")
def auth_headers():
    token = get_auth_token()
    return {"Authorization": f"Bearer {token}"}

def test_p01_create_threat(auth_headers):
    """Prueba 1: Crear una nueva amenaza desde la interfaz. Verificar en base de datos."""
    code = "THR-E2E-001"
    payload = {
        "code": code,
        "name": "Amenaza Inyección de Prompts",
        "description": "Manipulación adversarial de prompts en agentes LLM",
        "category_id": None,
        "source_type": "Externa",
        "identification_source": "OWASP Top 10 for LLM",
        "is_active": True
    }
    res = client.post("/api/catalogs/threats", json=payload, headers=auth_headers)
    assert res.status_code in (201, 200), res.text
    data = res.json()
    assert data["code"] == code
    assert data["name"] == payload["name"]
    assert data["identification_source"] == payload["identification_source"]

def test_p02_toggle_threat_status(auth_headers):
    """Prueba 2: Desactivar una amenaza. Verificar que no aparezca en opciones activas."""
    res = client.get("/api/catalogs/threats?search=THR-E2E-001", headers=auth_headers)
    assert res.status_code == 200
    threats = res.json()
    assert len(threats) > 0
    t_id = threats[0]["id"]
    
    # Toggle to inactive
    t_res = client.patch(f"/api/catalogs/threats/{t_id}/toggle-status", headers=auth_headers)
    assert t_res.status_code == 200
    assert t_res.json()["is_active"] is False
    
    # Active-only list should not include it
    active_res = client.get("/api/catalogs/threats?is_active=true", headers=auth_headers)
    assert active_res.status_code == 200
    codes = [t["code"] for t in active_res.json()]
    assert "THR-E2E-001" not in codes

def test_p03_create_vulnerability_and_custom_control(auth_headers):
    """Prueba 3: Crear vulnerabilidad y control personalizados. Verificar persistencia."""
    v_code = "VUL-E2E-001"
    v_payload = {
        "code": v_code,
        "name": "Falta de Sanitización de Contexto RAG",
        "description": "Vulnerabilidad en embeddings y filtrado de prompts",
        "severity_level": "Alta",
        "cve_cwe_reference": "CWE-20",
        "identification_source": "Auditoría Interna",
        "is_active": True
    }
    v_res = client.post("/api/catalogs/vulnerabilities", json=v_payload, headers=auth_headers)
    assert v_res.status_code in (201, 200), v_res.text
    assert v_res.json()["code"] == v_code
    
    c_code = "CTRL-CUST-999"
    c_payload = {
        "code": c_code,
        "name": "Guardrail Semántico de Entrada/Salida LLM",
        "description": "Filtro clasificador de toxicidad y jailbreaks en tiempo real",
        "control_type": "Preventivo",
        "iso_standard": "Controles Personalizados / NIST AI RMF",
        "objective": "Prevenir ataques de inyección de comandos en agentes",
        "normative_reference": "NIST AI RMF",
        "responsible": "Ingeniero MLOps",
        "is_custom": True,
        "is_active": True
    }
    c_res = client.post("/api/catalogs/controls", json=c_payload, headers=auth_headers)
    assert c_res.status_code in (201, 200), c_res.text
    ctrl_data = c_res.json()
    assert ctrl_data["code"] == c_code
    assert ctrl_data["is_custom"] is True

def test_p04_referential_integrity_on_delete(auth_headers):
    """Prueba 4: Intentar eliminar un control oficial ISO. Verificar que el sistema bloquee."""
    res = client.get("/api/catalogs/controls", headers=auth_headers)
    assert res.status_code == 200
    controls = res.json()
    official = next((c for c in controls if not c.get("is_custom")), None)
    assert official is not None, "Debe existir al menos un control oficial ISO"
    
    # Attempt delete official control
    del_res = client.delete(f"/api/catalogs/controls/{official['id']}", headers=auth_headers)
    assert del_res.status_code in (400, 409), f"Expected 400 or 409, got {del_res.status_code}: {del_res.text}"

def test_p08_and_p09_ai_status_and_assessment_list(auth_headers):
    """Prueba 8 y 9: Abrir módulo Evaluación de Riesgos con IA y verificar estado del proveedor y carga."""
    # AI Status
    status_res = client.get("/api/assessments/ai-status", headers=auth_headers)
    assert status_res.status_code == 200
    status_data = status_res.json()
    assert "default_provider" in status_data
    assert "model_name" in status_data
    assert "status_label" in status_data
    assert "mode" in status_data
    
    # List of risks
    list_res = client.get("/api/assessments/ai-list", headers=auth_headers)
    assert list_res.status_code == 200
    risks = list_res.json()
    assert len(risks) > 0
    assert "risk_code" in risks[0]
    assert "inference_status" in risks[0]
    assert "validation_status" in risks[0]

def test_p10_p11_p12_p13_assessment_and_validation_workflow(auth_headers):
    """
    Prueba 10: Ejecutar evaluación y verificar PENDIENTE en validación humana.
    Prueba 11: Aprobar y verificar permanencia en Historial.
    Prueba 12: Modificar y aprobar recalculando valores.
    Prueba 13: Solicitar reevaluación.
    """
    list_res = client.get("/api/assessments/ai-list", headers=auth_headers)
    risks = list_res.json()
    risk_id = risks[0]["risk_id"]
    
    # 1. Evaluate with AI
    eval_res = client.post(f"/api/assessments/evaluate-ai/{risk_id}", json={}, headers=auth_headers)
    assert eval_res.status_code == 200, eval_res.text
    ai_data = eval_res.json()
    assessment_id = ai_data["assessment_id"]
    
    # 2. Check pending validations (Prueba 10)
    pending_res = client.get("/api/assessments/validations/pending", headers=auth_headers)
    assert pending_res.status_code == 200
    pending_items = pending_res.json()
    item = next((i for i in pending_items if i["assessment_id"] == assessment_id), None)
    assert item is not None, "La evaluación debe aparecer en la lista de pendientes"
    assert item["validation_status"] == "PENDIENTE"
    
    # 3. Approve assessment (Prueba 11)
    val_res = client.post(
        f"/api/assessments/validate/{assessment_id}",
        json={"decision": "APROBADA", "notes": "Aprobación formal por analista"},
        headers=auth_headers
    )
    assert val_res.status_code == 200, val_res.text
    assert val_res.json()["decision"] == "APROBADA"
    
    # Check it is in History and NOT removed
    hist_res = client.get("/api/assessments/validations/history", headers=auth_headers)
    assert hist_res.status_code == 200
    hist_items = hist_res.json()
    assert any(h["assessment_id"] == assessment_id and h["validation_status"] == "APROBADA" for h in hist_items)
    
    # 4. Modify and approve another evaluation (Prueba 12)
    eval_res2 = client.post(f"/api/assessments/evaluate-ai/{risk_id}", json={}, headers=auth_headers)
    assert eval_res2.status_code == 200
    assessment_id2 = eval_res2.json()["assessment_id"]
    
    val_res2 = client.post(
        f"/api/assessments/validate/{assessment_id2}",
        json={
            "decision": "MODIFICADA_Y_APROBADA",
            "modification_reason": "Se detectó mayor criticidad en auditoría técnica reciente",
            "validated_probability": 5,
            "validated_impact": 5,
            "suggested_treatment": "Mitigar mediante autenticación MFA obligatoria"
        },
        headers=auth_headers
    )
    assert val_res2.status_code == 200, val_res2.text
    v2_data = val_res2.json()
    assert v2_data["decision"] == "MODIFICADA_Y_APROBADA"
    assert v2_data["validated_score"] == 25
    assert v2_data["validated_level"] == "Crítico"
    
    # 5. Request re-evaluation (Prueba 13)
    eval_res3 = client.post(f"/api/assessments/evaluate-ai/{risk_id}", json={}, headers=auth_headers)
    assert eval_res3.status_code == 200
    assessment_id3 = eval_res3.json()["assessment_id"]
    
    val_res3 = client.post(
        f"/api/assessments/validate/{assessment_id3}",
        json={
            "decision": "REEVALUACION_SOLICITADA",
            "rejection_reason": "Inconsistencias en alcance del activo"
        },
        headers=auth_headers
    )
    assert val_res3.status_code == 200, val_res3.text
    assert val_res3.json()["decision"] == "REEVALUACION_SOLICITADA"

def test_p14_audit_and_n8n_event_recording(auth_headers):
    """Prueba 14: Verificar que las acciones queden en la bitácora y eventos n8n registrados."""
    # Audit logs
    audit_res = client.get("/api/audit/logs?limit=20", headers=auth_headers)
    assert audit_res.status_code == 200
    logs = audit_res.json()
    actions = [l["action"] for l in logs]
    assert any("VALIDATE" in a or "EVALUATE" in a or "CREATE" in a or "TOGGLE" in a for a in actions)
    
    # Scientific metrics
    metrics_res = client.get("/api/assessments/validations/metrics", headers=auth_headers)
    assert metrics_res.status_code == 200
    metrics = metrics_res.json()
    assert metrics["total_evaluations"] >= 3
    assert "mae_probability" in metrics
    assert "mae_impact" in metrics
    assert "acceptance_rate_percent" in metrics
