"""Threat, Vulnerability and Control schemas (Module 3 - Catalogs CRUD)."""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict, Field


# ----------------------------------------------------
# Threat Categories
# ----------------------------------------------------
class ThreatCategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    code: str
    name: str
    description: Optional[str] = None


# ----------------------------------------------------
# Threats
# ----------------------------------------------------
class ThreatBase(BaseModel):
    code: str = Field(..., min_length=2, max_length=50, description="Código único de amenaza (ej. AMN-001)")
    name: str = Field(..., min_length=3, max_length=200, description="Nombre de la amenaza")
    description: Optional[str] = None
    category_id: Optional[str] = None
    source_type: str = Field("Humana / Externa", description="Tipo de origen: Humana / Externa, Humana / Interna, Tecnológica, Natural")
    identification_source: str = Field("Interna / Identificación Operativa", description="Fuente de identificación")
    is_active: bool = True


class ThreatCreate(ThreatBase):
    pass


class ThreatUpdate(BaseModel):
    code: Optional[str] = None
    name: Optional[str] = None
    description: Optional[str] = None
    category_id: Optional[str] = None
    source_type: Optional[str] = None
    identification_source: Optional[str] = None
    is_active: Optional[bool] = None


class SimpleRiskRef(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    code: str
    name: str
    department: str
    status: str


class ThreatResponse(ThreatBase):
    model_config = ConfigDict(from_attributes=True)
    id: str
    category: Optional[ThreatCategoryResponse] = None
    risks_count: int = 0
    created_at: datetime
    updated_at: Optional[datetime] = None


class ThreatDetailResponse(ThreatResponse):
    associated_risks: List[SimpleRiskRef] = []


# ----------------------------------------------------
# Vulnerability Categories
# ----------------------------------------------------
class VulnerabilityCategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    code: str
    name: str
    description: Optional[str] = None


# ----------------------------------------------------
# Vulnerabilities
# ----------------------------------------------------
class VulnerabilityBase(BaseModel):
    code: str = Field(..., min_length=2, max_length=50, description="Código de vulnerabilidad (ej. VULN-001)")
    name: str = Field(..., min_length=3, max_length=200, description="Nombre descriptivo")
    description: Optional[str] = None
    category_id: Optional[str] = None
    severity_level: str = Field("Media", description="Severidad: Baja, Media, Alta, Crítica")
    asset_id: Optional[str] = None
    cve_cwe_reference: Optional[str] = None
    identification_source: str = Field("Escaneo de Vulnerabilidades / CISA", description="Fuente de identificación")
    is_active: bool = True


class VulnerabilityCreate(VulnerabilityBase):
    pass


class VulnerabilityUpdate(BaseModel):
    code: Optional[str] = None
    name: Optional[str] = None
    description: Optional[str] = None
    category_id: Optional[str] = None
    severity_level: Optional[str] = None
    asset_id: Optional[str] = None
    cve_cwe_reference: Optional[str] = None
    identification_source: Optional[str] = None
    is_active: Optional[bool] = None


class SimpleAssetRef(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    code: str
    name: str
    classification: str


class VulnerabilityResponse(VulnerabilityBase):
    model_config = ConfigDict(from_attributes=True)
    id: str
    category: Optional[VulnerabilityCategoryResponse] = None
    asset: Optional[SimpleAssetRef] = None
    risks_count: int = 0
    created_at: datetime
    updated_at: Optional[datetime] = None


class VulnerabilityDetailResponse(VulnerabilityResponse):
    associated_risks: List[SimpleRiskRef] = []


# ----------------------------------------------------
# Controls (ISO 27001 & Custom)
# ----------------------------------------------------
class ExistingControlBase(BaseModel):
    code: str = Field(..., min_length=2, max_length=50, description="Identificador o código del control (ej. A.8.8, CTRL-001)")
    name: str = Field(..., min_length=3, max_length=200, description="Nombre del control")
    control_type: str = Field("Preventivo", description="Tipo de control: Preventivo, Detectivo, Correctivo")
    iso_standard: str = Field("ISO/IEC 27001:2022 Anexo A", description="Estándar o referencia general")
    normative_reference: Optional[str] = None
    objective: Optional[str] = None
    responsible: Optional[str] = None
    description: Optional[str] = None
    is_custom: bool = False
    is_active: bool = True


class ExistingControlCreate(ExistingControlBase):
    pass


class ExistingControlUpdate(BaseModel):
    code: Optional[str] = None
    name: Optional[str] = None
    control_type: Optional[str] = None
    iso_standard: Optional[str] = None
    normative_reference: Optional[str] = None
    objective: Optional[str] = None
    responsible: Optional[str] = None
    description: Optional[str] = None
    is_custom: Optional[bool] = None
    is_active: Optional[bool] = None


class ExistingControlResponse(ExistingControlBase):
    model_config = ConfigDict(from_attributes=True)
    id: str
    treatments_count: int = 0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class SimpleTreatmentRef(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    title: str
    strategy: str
    status: str


class ExistingControlDetailResponse(ExistingControlResponse):
    associated_treatments: List[SimpleTreatmentRef] = []


# ----------------------------------------------------
# Identification Sources
# ----------------------------------------------------
class IdentificationSourceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    description: Optional[str] = None
