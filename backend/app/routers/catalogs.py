"""Catalogs API router: Full CRUD for Threats, Vulnerabilities and Controls (Module 3)."""
from typing import List, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status, Request, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_, desc, cast, String

from app.database import get_db
from app.models.threat_vuln import (
    Threat, Vulnerability, ThreatCategory, VulnerabilityCategory,
    ExistingControl, IdentificationSource
)
from app.models.risk import Risk
from app.models.treatment import RiskTreatment
from app.models.user import User
from app.schemas.threat_vuln import (
    ThreatResponse, ThreatDetailResponse, ThreatCreate, ThreatUpdate, ThreatCategoryResponse,
    VulnerabilityResponse, VulnerabilityDetailResponse, VulnerabilityCreate, VulnerabilityUpdate,
    VulnerabilityCategoryResponse,
    ExistingControlResponse, ExistingControlDetailResponse, ExistingControlCreate, ExistingControlUpdate,
    IdentificationSourceResponse, SimpleRiskRef, SimpleTreatmentRef
)
from app.dependencies import get_current_user, require_role, get_client_ip
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/catalogs", tags=["Catálogos CRUD"])

CATALOG_MANAGERS = ["Administrador", "Gestor de riesgos", "Analista de ciberseguridad"]


# ============================================================================
# 1. THREATS (AMENAZAS) CRUD
# ============================================================================

@router.get("/threats", response_model=List[ThreatResponse])
def get_threats(
    search: Optional[str] = None,
    category_id: Optional[str] = None,
    source_type: Optional[str] = None,
    is_active: Optional[bool] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List and filter threat catalog with associated risks count."""
    query = db.query(Threat)
    if is_active is not None:
        query = query.filter(Threat.is_active == is_active)
    if category_id:
        query = query.filter(Threat.category_id == category_id)
    if source_type:
        query = query.filter(Threat.source_type == source_type)
    if search:
        search_filter = or_(
            Threat.code.ilike(f"%{search}%"),
            Threat.name.ilike(f"%{search}%"),
            Threat.description.ilike(f"%{search}%")
        )
        query = query.filter(search_filter)

    threats = query.order_by(Threat.code.asc()).offset(skip).limit(limit).all()

    results = []
    for t in threats:
        count = db.query(Risk).filter(Risk.threat_id == t.id, Risk.is_deleted == None).count()
        resp = ThreatResponse.model_validate(t)
        resp.risks_count = count
        results.append(resp)
    return results


@router.get("/threats/{threat_id}", response_model=ThreatDetailResponse)
def get_threat_detail(
    threat_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve detailed threat information including associated risks."""
    threat = db.query(Threat).filter(Threat.id == threat_id).first()
    if not threat:
        raise HTTPException(status_code=404, detail="Amenaza no encontrada.")

    risks = db.query(Risk).filter(Risk.threat_id == threat.id, Risk.is_deleted == None).all()
    resp = ThreatDetailResponse.model_validate(threat)
    resp.risks_count = len(risks)
    resp.associated_risks = [SimpleRiskRef.model_validate(r) for r in risks]
    return resp


@router.post("/threats", response_model=ThreatResponse, status_code=status.HTTP_201_CREATED)
def create_threat(
    threat_in: ThreatCreate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_role(CATALOG_MANAGERS))
):
    """Register a new threat in the catalog."""
    code_normalized = threat_in.code.strip().upper()
    existing = db.query(Threat).filter(Threat.code == code_normalized).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"Ya existe una amenaza con el código '{code_normalized}'.")

    if threat_in.category_id:
        cat = db.query(ThreatCategory).filter(ThreatCategory.id == threat_in.category_id).first()
        if not cat:
            raise HTTPException(status_code=400, detail="La categoría de amenaza seleccionada no existe.")

    threat = Threat(
        code=code_normalized,
        name=threat_in.name.strip(),
        description=threat_in.description,
        category_id=threat_in.category_id,
        source_type=threat_in.source_type,
        identification_source=threat_in.identification_source,
        is_active=threat_in.is_active
    )
    db.add(threat)
    db.commit()
    db.refresh(threat)

    record_audit_log(
        db, module="Catálogos", action="CREATE_THREAT",
        username=user.username, user_id=user.id,
        entity_name="Threat", entity_id=threat.id, ip_address=get_client_ip(request),
        details={"code": threat.code, "name": threat.name, "source_type": threat.source_type}
    )

    resp = ThreatResponse.model_validate(threat)
    resp.risks_count = 0
    return resp


@router.put("/threats/{threat_id}", response_model=ThreatResponse)
def update_threat(
    threat_id: str,
    threat_in: ThreatUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_role(CATALOG_MANAGERS))
):
    """Update existing threat."""
    threat = db.query(Threat).filter(Threat.id == threat_id).first()
    if not threat:
        raise HTTPException(status_code=404, detail="Amenaza no encontrada.")

    if threat_in.code is not None:
        code_normalized = threat_in.code.strip().upper()
        if code_normalized != threat.code:
            existing = db.query(Threat).filter(Threat.code == code_normalized, Threat.id != threat_id).first()
            if existing:
                raise HTTPException(status_code=400, detail=f"Ya existe otra amenaza con el código '{code_normalized}'.")
            threat.code = code_normalized

    if threat_in.name is not None:
        threat.name = threat_in.name.strip()
    if threat_in.description is not None:
        threat.description = threat_in.description
    if threat_in.category_id is not None:
        if threat_in.category_id:
            cat = db.query(ThreatCategory).filter(ThreatCategory.id == threat_in.category_id).first()
            if not cat:
                raise HTTPException(status_code=400, detail="La categoría de amenaza seleccionada no existe.")
        threat.category_id = threat_in.category_id
    if threat_in.source_type is not None:
        threat.source_type = threat_in.source_type
    if threat_in.identification_source is not None:
        threat.identification_source = threat_in.identification_source
    if threat_in.is_active is not None:
        threat.is_active = threat_in.is_active

    threat.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(threat)

    record_audit_log(
        db, module="Catálogos", action="UPDATE_THREAT",
        username=user.username, user_id=user.id,
        entity_name="Threat", entity_id=threat.id, ip_address=get_client_ip(request),
        details={"code": threat.code, "name": threat.name, "is_active": threat.is_active}
    )

    risks_count = db.query(Risk).filter(Risk.threat_id == threat.id, Risk.is_deleted == None).count()
    resp = ThreatResponse.model_validate(threat)
    resp.risks_count = risks_count
    return resp


@router.patch("/threats/{threat_id}/toggle-status", response_model=ThreatResponse)
def toggle_threat_status(
    threat_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_role(CATALOG_MANAGERS))
):
    """Toggle threat active / inactive state."""
    threat = db.query(Threat).filter(Threat.id == threat_id).first()
    if not threat:
        raise HTTPException(status_code=404, detail="Amenaza no encontrada.")

    threat.is_active = not threat.is_active
    threat.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(threat)

    record_audit_log(
        db, module="Catálogos", action="TOGGLE_THREAT_STATUS",
        username=user.username, user_id=user.id,
        entity_name="Threat", entity_id=threat.id, ip_address=get_client_ip(request),
        details={"code": threat.code, "new_status": "Activo" if threat.is_active else "Inactivo"}
    )

    risks_count = db.query(Risk).filter(Risk.threat_id == threat.id, Risk.is_deleted == None).count()
    resp = ThreatResponse.model_validate(threat)
    resp.risks_count = risks_count
    return resp


@router.delete("/threats/{threat_id}")
def delete_threat(
    threat_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_role(["Administrador"]))
):
    """
    Delete threat. Enforces referential integrity:
    If referenced by any risk, physical deletion is forbidden and status should be toggled instead.
    """
    threat = db.query(Threat).filter(Threat.id == threat_id).first()
    if not threat:
        raise HTTPException(status_code=404, detail="Amenaza no encontrada.")

    risks_count = db.query(Risk).filter(Risk.threat_id == threat.id, Risk.is_deleted == None).count()
    if risks_count > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"No se puede eliminar la amenaza '{threat.code}' porque está referenciada por {risks_count} escenario(s) de riesgo. Utilice la desactivación lógica para preservar la trazabilidad histórica."
        )

    code = threat.code
    db.delete(threat)
    db.commit()

    record_audit_log(
        db, module="Catálogos", action="DELETE_THREAT",
        username=user.username, user_id=user.id,
        entity_name="Threat", entity_id=threat_id, ip_address=get_client_ip(request),
        details={"code": code}
    )
    return {"message": f"Amenaza '{code}' eliminada con éxito."}


# ============================================================================
# 2. VULNERABILITIES (VULNERABILIDADES) CRUD
# ============================================================================

@router.get("/vulnerabilities", response_model=List[VulnerabilityResponse])
def get_vulnerabilities(
    search: Optional[str] = None,
    category_id: Optional[str] = None,
    severity_level: Optional[str] = None,
    is_active: Optional[bool] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List and filter vulnerability catalog with associated risks count."""
    query = db.query(Vulnerability)
    if is_active is not None:
        query = query.filter(Vulnerability.is_active == is_active)
    if category_id:
        query = query.filter(Vulnerability.category_id == category_id)
    if severity_level:
        query = query.filter(Vulnerability.severity_level == severity_level)
    if search:
        search_filter = or_(
            Vulnerability.code.ilike(f"%{search}%"),
            Vulnerability.name.ilike(f"%{search}%"),
            Vulnerability.description.ilike(f"%{search}%"),
            Vulnerability.cve_cwe_reference.ilike(f"%{search}%")
        )
        query = query.filter(search_filter)

    vulns = query.order_by(Vulnerability.code.asc()).offset(skip).limit(limit).all()

    results = []
    for v in vulns:
        count = db.query(Risk).filter(Risk.vulnerability_id == v.id, Risk.is_deleted == None).count()
        resp = VulnerabilityResponse.model_validate(v)
        resp.risks_count = count
        results.append(resp)
    return results


@router.get("/vulnerabilities/{vuln_id}", response_model=VulnerabilityDetailResponse)
def get_vulnerability_detail(
    vuln_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve detailed vulnerability information including associated risks."""
    vuln = db.query(Vulnerability).filter(Vulnerability.id == vuln_id).first()
    if not vuln:
        raise HTTPException(status_code=404, detail="Vulnerabilidad no encontrada.")

    risks = db.query(Risk).filter(Risk.vulnerability_id == vuln.id, Risk.is_deleted == None).all()
    resp = VulnerabilityDetailResponse.model_validate(vuln)
    resp.risks_count = len(risks)
    resp.associated_risks = [SimpleRiskRef.model_validate(r) for r in risks]
    return resp


@router.post("/vulnerabilities", response_model=VulnerabilityResponse, status_code=status.HTTP_201_CREATED)
def create_vulnerability(
    vuln_in: VulnerabilityCreate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_role(CATALOG_MANAGERS))
):
    """Register a new vulnerability in the catalog."""
    code_normalized = vuln_in.code.strip().upper()
    existing = db.query(Vulnerability).filter(Vulnerability.code == code_normalized).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"Ya existe una vulnerabilidad con el código '{code_normalized}'.")

    if vuln_in.category_id:
        cat = db.query(VulnerabilityCategory).filter(VulnerabilityCategory.id == vuln_in.category_id).first()
        if not cat:
            raise HTTPException(status_code=400, detail="La categoría seleccionada no existe.")

    vuln = Vulnerability(
        code=code_normalized,
        name=vuln_in.name.strip(),
        description=vuln_in.description,
        category_id=vuln_in.category_id,
        severity_level=vuln_in.severity_level,
        asset_id=vuln_in.asset_id,
        cve_cwe_reference=vuln_in.cve_cwe_reference.strip() if vuln_in.cve_cwe_reference else None,
        identification_source=vuln_in.identification_source,
        is_active=vuln_in.is_active
    )
    db.add(vuln)
    db.commit()
    db.refresh(vuln)

    record_audit_log(
        db, module="Catálogos", action="CREATE_VULNERABILITY",
        username=user.username, user_id=user.id,
        entity_name="Vulnerability", entity_id=vuln.id, ip_address=get_client_ip(request),
        details={"code": vuln.code, "name": vuln.name, "severity": vuln.severity_level}
    )

    resp = VulnerabilityResponse.model_validate(vuln)
    resp.risks_count = 0
    return resp


@router.put("/vulnerabilities/{vuln_id}", response_model=VulnerabilityResponse)
def update_vulnerability(
    vuln_id: str,
    vuln_in: VulnerabilityUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_role(CATALOG_MANAGERS))
):
    """Update existing vulnerability."""
    vuln = db.query(Vulnerability).filter(Vulnerability.id == vuln_id).first()
    if not vuln:
        raise HTTPException(status_code=404, detail="Vulnerabilidad no encontrada.")

    if vuln_in.code is not None:
        code_normalized = vuln_in.code.strip().upper()
        if code_normalized != vuln.code:
            existing = db.query(Vulnerability).filter(Vulnerability.code == code_normalized, Vulnerability.id != vuln_id).first()
            if existing:
                raise HTTPException(status_code=400, detail=f"Ya existe otra vulnerabilidad con el código '{code_normalized}'.")
            vuln.code = code_normalized

    if vuln_in.name is not None:
        vuln.name = vuln_in.name.strip()
    if vuln_in.description is not None:
        vuln.description = vuln_in.description
    if vuln_in.category_id is not None:
        if vuln_in.category_id:
            cat = db.query(VulnerabilityCategory).filter(VulnerabilityCategory.id == vuln_in.category_id).first()
            if not cat:
                raise HTTPException(status_code=400, detail="La categoría seleccionada no existe.")
        vuln.category_id = vuln_in.category_id
    if vuln_in.severity_level is not None:
        vuln.severity_level = vuln_in.severity_level
    if vuln_in.asset_id is not None:
        vuln.asset_id = vuln_in.asset_id
    if vuln_in.cve_cwe_reference is not None:
        vuln.cve_cwe_reference = vuln_in.cve_cwe_reference.strip() if vuln_in.cve_cwe_reference else None
    if vuln_in.identification_source is not None:
        vuln.identification_source = vuln_in.identification_source
    if vuln_in.is_active is not None:
        vuln.is_active = vuln_in.is_active

    vuln.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(vuln)

    record_audit_log(
        db, module="Catálogos", action="UPDATE_VULNERABILITY",
        username=user.username, user_id=user.id,
        entity_name="Vulnerability", entity_id=vuln.id, ip_address=get_client_ip(request),
        details={"code": vuln.code, "name": vuln.name, "is_active": vuln.is_active}
    )

    risks_count = db.query(Risk).filter(Risk.vulnerability_id == vuln.id, Risk.is_deleted == None).count()
    resp = VulnerabilityResponse.model_validate(vuln)
    resp.risks_count = risks_count
    return resp


@router.patch("/vulnerabilities/{vuln_id}/toggle-status", response_model=VulnerabilityResponse)
def toggle_vulnerability_status(
    vuln_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_role(CATALOG_MANAGERS))
):
    """Toggle vulnerability active / inactive state."""
    vuln = db.query(Vulnerability).filter(Vulnerability.id == vuln_id).first()
    if not vuln:
        raise HTTPException(status_code=404, detail="Vulnerabilidad no encontrada.")

    vuln.is_active = not vuln.is_active
    vuln.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(vuln)

    record_audit_log(
        db, module="Catálogos", action="TOGGLE_VULNERABILITY_STATUS",
        username=user.username, user_id=user.id,
        entity_name="Vulnerability", entity_id=vuln.id, ip_address=get_client_ip(request),
        details={"code": vuln.code, "new_status": "Activo" if vuln.is_active else "Inactivo"}
    )

    risks_count = db.query(Risk).filter(Risk.vulnerability_id == vuln.id, Risk.is_deleted == None).count()
    resp = VulnerabilityResponse.model_validate(vuln)
    resp.risks_count = risks_count
    return resp


@router.delete("/vulnerabilities/{vuln_id}")
def delete_vulnerability(
    vuln_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_role(["Administrador"]))
):
    """Delete vulnerability with referential integrity check."""
    vuln = db.query(Vulnerability).filter(Vulnerability.id == vuln_id).first()
    if not vuln:
        raise HTTPException(status_code=404, detail="Vulnerabilidad no encontrada.")

    risks_count = db.query(Risk).filter(Risk.vulnerability_id == vuln.id, Risk.is_deleted == None).count()
    if risks_count > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"No se puede eliminar la vulnerabilidad '{vuln.code}' porque está referenciada por {risks_count} escenario(s) de riesgo. Utilice la desactivación lógica para conservar la integridad."
        )

    code = vuln.code
    db.delete(vuln)
    db.commit()

    record_audit_log(
        db, module="Catálogos", action="DELETE_VULNERABILITY",
        username=user.username, user_id=user.id,
        entity_name="Vulnerability", entity_id=vuln_id, ip_address=get_client_ip(request),
        details={"code": code}
    )
    return {"message": f"Vulnerabilidad '{code}' eliminada con éxito."}


# ============================================================================
# 3. CONTROLS (CONTROLES ISO 27001 Y PERSONALIZADOS) CRUD
# ============================================================================

@router.get("/controls", response_model=List[ExistingControlResponse])
def get_controls(
    search: Optional[str] = None,
    control_type: Optional[str] = None,
    is_custom: Optional[bool] = None,
    is_active: Optional[bool] = None,
    skip: int = 0,
    limit: int = 150,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List controls with filters for type, custom/official, and active state."""
    query = db.query(ExistingControl)
    if is_active is not None:
        query = query.filter(ExistingControl.is_active == is_active)
    if is_custom is not None:
        query = query.filter(ExistingControl.is_custom == is_custom)
    if control_type:
        query = query.filter(ExistingControl.control_type == control_type)
    if search:
        search_filter = or_(
            ExistingControl.code.ilike(f"%{search}%"),
            ExistingControl.name.ilike(f"%{search}%"),
            ExistingControl.description.ilike(f"%{search}%"),
            ExistingControl.objective.ilike(f"%{search}%")
        )
        query = query.filter(search_filter)

    controls = query.order_by(ExistingControl.is_custom.asc(), ExistingControl.code.asc()).offset(skip).limit(limit).all()

    results = []
    for c in controls:
        # Check treatments count
        treatments_count = (
            db.query(RiskTreatment)
            .filter(cast(RiskTreatment.associated_controls, String).ilike(f"%{c.code}%"))
            .count()
        )
        resp = ExistingControlResponse.model_validate(c)
        resp.treatments_count = treatments_count
        results.append(resp)
    return results


@router.get("/controls/{control_id}", response_model=ExistingControlDetailResponse)
def get_control_detail(
    control_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve detailed control information including associated treatments."""
    ctrl = db.query(ExistingControl).filter(ExistingControl.id == control_id).first()
    if not ctrl:
        raise HTTPException(status_code=404, detail="Control no encontrado.")

    treatments = (
        db.query(RiskTreatment)
        .filter(cast(RiskTreatment.associated_controls, String).ilike(f"%{ctrl.code}%"))
        .all()
    )
    resp = ExistingControlDetailResponse.model_validate(ctrl)
    resp.treatments_count = len(treatments)
    resp.associated_treatments = [SimpleTreatmentRef.model_validate(t) for t in treatments]
    return resp


@router.post("/controls", response_model=ExistingControlResponse, status_code=status.HTTP_201_CREATED)
def create_control(
    ctrl_in: ExistingControlCreate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_role(CATALOG_MANAGERS))
):
    """Register a new security control (custom or organizational)."""
    code_normalized = ctrl_in.code.strip()
    existing = db.query(ExistingControl).filter(ExistingControl.code == code_normalized).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"Ya existe un control con el código '{code_normalized}'.")

    ctrl = ExistingControl(
        code=code_normalized,
        name=ctrl_in.name.strip(),
        control_type=ctrl_in.control_type,
        iso_standard=ctrl_in.iso_standard,
        normative_reference=ctrl_in.normative_reference,
        objective=ctrl_in.objective,
        responsible=ctrl_in.responsible,
        description=ctrl_in.description,
        is_custom=ctrl_in.is_custom if ctrl_in.is_custom is not None else True,
        is_active=ctrl_in.is_active
    )
    db.add(ctrl)
    db.commit()
    db.refresh(ctrl)

    record_audit_log(
        db, module="Catálogos", action="CREATE_CONTROL",
        username=user.username, user_id=user.id,
        entity_name="ExistingControl", entity_id=ctrl.id, ip_address=get_client_ip(request),
        details={"code": ctrl.code, "name": ctrl.name, "is_custom": ctrl.is_custom}
    )

    resp = ExistingControlResponse.model_validate(ctrl)
    resp.treatments_count = 0
    return resp


@router.put("/controls/{control_id}", response_model=ExistingControlResponse)
def update_control(
    control_id: str,
    ctrl_in: ExistingControlUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_role(CATALOG_MANAGERS))
):
    """Update existing control."""
    ctrl = db.query(ExistingControl).filter(ExistingControl.id == control_id).first()
    if not ctrl:
        raise HTTPException(status_code=404, detail="Control no encontrado.")

    if ctrl_in.code is not None:
        code_normalized = ctrl_in.code.strip()
        if code_normalized != ctrl.code:
            existing = db.query(ExistingControl).filter(ExistingControl.code == code_normalized, ExistingControl.id != control_id).first()
            if existing:
                raise HTTPException(status_code=400, detail=f"Ya existe otro control con el código '{code_normalized}'.")
            ctrl.code = code_normalized

    if ctrl_in.name is not None:
        ctrl.name = ctrl_in.name.strip()
    if ctrl_in.control_type is not None:
        ctrl.control_type = ctrl_in.control_type
    if ctrl_in.iso_standard is not None:
        ctrl.iso_standard = ctrl_in.iso_standard
    if ctrl_in.normative_reference is not None:
        ctrl.normative_reference = ctrl_in.normative_reference
    if ctrl_in.objective is not None:
        ctrl.objective = ctrl_in.objective
    if ctrl_in.responsible is not None:
        ctrl.responsible = ctrl_in.responsible
    if ctrl_in.description is not None:
        ctrl.description = ctrl_in.description
    if ctrl_in.is_custom is not None:
        ctrl.is_custom = ctrl_in.is_custom
    if ctrl_in.is_active is not None:
        ctrl.is_active = ctrl_in.is_active

    ctrl.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(ctrl)

    record_audit_log(
        db, module="Catálogos", action="UPDATE_CONTROL",
        username=user.username, user_id=user.id,
        entity_name="ExistingControl", entity_id=ctrl.id, ip_address=get_client_ip(request),
        details={"code": ctrl.code, "name": ctrl.name, "is_active": ctrl.is_active}
    )

    treatments_count = (
        db.query(RiskTreatment)
        .filter(cast(RiskTreatment.associated_controls, String).ilike(f"%{ctrl.code}%"))
        .count()
    )
    resp = ExistingControlResponse.model_validate(ctrl)
    resp.treatments_count = treatments_count
    return resp


@router.patch("/controls/{control_id}/toggle-status", response_model=ExistingControlResponse)
def toggle_control_status(
    control_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_role(CATALOG_MANAGERS))
):
    """Toggle control active / inactive state."""
    ctrl = db.query(ExistingControl).filter(ExistingControl.id == control_id).first()
    if not ctrl:
        raise HTTPException(status_code=404, detail="Control no encontrado.")

    ctrl.is_active = not ctrl.is_active
    ctrl.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(ctrl)

    record_audit_log(
        db, module="Catálogos", action="TOGGLE_CONTROL_STATUS",
        username=user.username, user_id=user.id,
        entity_name="ExistingControl", entity_id=ctrl.id, ip_address=get_client_ip(request),
        details={"code": ctrl.code, "new_status": "Activo" if ctrl.is_active else "Inactivo"}
    )

    treatments_count = (
        db.query(RiskTreatment)
        .filter(cast(RiskTreatment.associated_controls, String).ilike(f"%{ctrl.code}%"))
        .count()
    )
    resp = ExistingControlResponse.model_validate(ctrl)
    resp.treatments_count = treatments_count
    return resp


@router.delete("/controls/{control_id}")
def delete_control(
    control_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_role(["Administrador"]))
):
    """Delete control with referential integrity check."""
    ctrl = db.query(ExistingControl).filter(ExistingControl.id == control_id).first()
    if not ctrl:
        raise HTTPException(status_code=404, detail="Control no encontrado.")

    if not ctrl.is_custom:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Los controles oficiales del estándar ISO/IEC 27001 ('{ctrl.code}') no pueden eliminarse físicamente del catálogo base. Utilice la desactivación lógica para conservarlo en auditoría."
        )

    # Check risks referencing this control in existing_controls
    risks_count = (
        db.query(Risk)
        .filter(Risk.existing_controls.ilike(f"%{ctrl.code}%"), Risk.is_deleted == None)
        .count()
    )
    if risks_count > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"No se puede eliminar el control '{ctrl.code}' porque está referenciado por {risks_count} escenario(s) de riesgo. Utilice la desactivación para preservar la trazabilidad."
        )

    treatments_count = (
        db.query(RiskTreatment)
        .filter(cast(RiskTreatment.associated_controls, String).ilike(f"%{ctrl.code}%"))
        .count()
    )
    if treatments_count > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"No se puede eliminar el control '{ctrl.code}' porque está vinculado a {treatments_count} plan(es) de tratamiento. Utilice la desactivación para preservar los registros de auditoría."
        )

    code = ctrl.code
    db.delete(ctrl)
    db.commit()

    record_audit_log(
        db, module="Catálogos", action="DELETE_CONTROL",
        username=user.username, user_id=user.id,
        entity_name="ExistingControl", entity_id=control_id, ip_address=get_client_ip(request),
        details={"code": code}
    )
    return {"message": f"Control '{code}' eliminado con éxito."}


# ============================================================================
# 4. CATEGORIES & SOURCES
# ============================================================================

@router.get("/threat-categories", response_model=List[ThreatCategoryResponse])
def get_threat_categories(db: Session = Depends(get_db)):
    """List threat categories."""
    cats = db.query(ThreatCategory).order_by(ThreatCategory.name.asc()).all()
    return [ThreatCategoryResponse.model_validate(c) for c in cats]


@router.get("/vulnerability-categories", response_model=List[VulnerabilityCategoryResponse])
def get_vulnerability_categories(db: Session = Depends(get_db)):
    """List vulnerability categories."""
    cats = db.query(VulnerabilityCategory).order_by(VulnerabilityCategory.name.asc()).all()
    return [VulnerabilityCategoryResponse.model_validate(c) for c in cats]


@router.get("/sources", response_model=List[IdentificationSourceResponse])
def get_sources(db: Session = Depends(get_db)):
    """List risk identification sources."""
    sources = db.query(IdentificationSource).order_by(IdentificationSource.name.asc()).all()
    return [IdentificationSourceResponse.model_validate(s) for s in sources]
