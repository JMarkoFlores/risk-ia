"""Risk CRUD, Deterministic Calculation and Rubric Tests."""
import pytest
from app.services.risk_service import calculate_risk_score_and_level


def test_deterministic_score_calculation(db_session):
    """
    Test strictly deterministic risk score calculation:
    Score = P * I.
    Bajo: 1..4, Medio: 5..9, Alto: 10..16, Crítico: 17..25.
    """
    # 1 x 1 = 1 -> Bajo
    s, lvl = calculate_risk_score_and_level(db_session, 1, 1)
    assert s == 1 and lvl == "Bajo"

    # 2 x 2 = 4 -> Bajo
    s, lvl = calculate_risk_score_and_level(db_session, 2, 2)
    assert s == 4 and lvl == "Bajo"

    # 3 x 3 = 9 -> Medio
    s, lvl = calculate_risk_score_and_level(db_session, 3, 3)
    assert s == 9 and lvl == "Medio"

    # 4 x 4 = 16 -> Alto
    s, lvl = calculate_risk_score_and_level(db_session, 4, 4)
    assert s == 16 and lvl == "Alto"

    # 5 x 5 = 25 -> Crítico
    s, lvl = calculate_risk_score_and_level(db_session, 5, 5)
    assert s == 25 and lvl == "Crítico"

    # 4 x 5 = 20 -> Crítico
    s, lvl = calculate_risk_score_and_level(db_session, 4, 5)
    assert s == 20 and lvl == "Crítico"


def test_list_risks_api(client, analista_token):
    """Test risks listing with summary scores."""
    headers = {"Authorization": f"Bearer {analista_token}"}
    resp = client.get("/api/risks", headers=headers)
    assert resp.status_code == 200
    risks = resp.json()
    assert len(risks) >= 6
    assert "current_score" in risks[0]
    assert "current_level" in risks[0]


def test_create_risk_api(client, analista_token, db_session):
    """Test creating a new risk scenario."""
    from app.models.asset import Asset
    from app.models.threat_vuln import Threat, Vulnerability

    asset = db_session.query(Asset).first()
    threat = db_session.query(Threat).first()
    vuln = db_session.query(Vulnerability).first()

    headers = {"Authorization": f"Bearer {analista_token}"}
    payload = {
        "code": "RSK-NEW-999",
        "name": "Prueba de Integración Nuevo Riesgo",
        "description": "Descripción de prueba para verificar creación",
        "asset_id": asset.id,
        "threat_id": threat.id,
        "vulnerability_id": vuln.id,
        "scenario": "Escenario detallado de prueba de penetración",
        "consequences": "Posible indisponibilidad parcial",
        "existing_controls": "Controles perimetrales de firewall",
        "department": "Tecnología"
    }
    resp = client.post("/api/risks", json=payload, headers=headers)
    assert resp.status_code == 201
    assert resp.json()["code"] == "RSK-NEW-999"
