"""Information Asset Management API router."""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.asset import Asset
from app.models.user import User
from app.schemas.asset import AssetCreate, AssetUpdate, AssetResponse
from app.dependencies import get_current_user, require_role, get_client_ip
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/assets", tags=["Activos de Información"])


@router.get("", response_model=List[AssetResponse])
def list_assets(
    category: Optional[str] = None,
    department: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List and filter information assets."""
    query = db.query(Asset)
    if category:
        query = query.filter(Asset.category == category)
    if department:
        query = query.filter(Asset.department == department)
    if search:
        query = query.filter(Asset.name.ilike(f"%{search}%") | Asset.code.ilike(f"%{search}%"))
    
    return [AssetResponse.model_validate(a) for a in query.all()]


@router.post("", response_model=AssetResponse, status_code=status.HTTP_201_CREATED)
def create_asset(
    asset_in: AssetCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Register a new information asset."""
    if db.query(Asset).filter(Asset.code == asset_in.code).first():
        raise HTTPException(status_code=400, detail="El código de activo ya está registrado.")

    asset = Asset(**asset_in.model_dump())
    db.add(asset)
    db.commit()
    db.refresh(asset)

    record_audit_log(
        db, module="Activos", action="CREATE_ASSET",
        username=current_user.username, user_id=current_user.id,
        entity_name="Asset", entity_id=asset.id, ip_address=get_client_ip(request),
        details={"code": asset.code, "name": asset.name, "category": asset.category}
    )
    return AssetResponse.model_validate(asset)


@router.get("/{asset_id}", response_model=AssetResponse)
def get_asset(
    asset_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve details of a specific asset."""
    asset = db.query(Asset).filter(Asset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Activo no encontrado.")
    return AssetResponse.model_validate(asset)


@router.put("/{asset_id}", response_model=AssetResponse)
def update_asset(
    asset_id: str,
    asset_in: AssetUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update asset attributes and CIA ratings."""
    asset = db.query(Asset).filter(Asset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Activo no encontrado.")

    for field, val in asset_in.model_dump(exclude_unset=True).items():
        setattr(asset, field, val)

    db.commit()
    db.refresh(asset)

    record_audit_log(
        db, module="Activos", action="UPDATE_ASSET",
        username=current_user.username, user_id=current_user.id,
        entity_name="Asset", entity_id=asset.id, ip_address=get_client_ip(request)
    )
    return AssetResponse.model_validate(asset)


@router.delete("/{asset_id}")
def delete_asset(
    asset_id: str,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_role(["Administrador", "Gestor de riesgos"]))
):
    """Delete asset if no risks are associated."""
    asset = db.query(Asset).filter(Asset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Activo no encontrado.")
    if asset.risks:
        raise HTTPException(
            status_code=400,
            detail=f"No se puede eliminar el activo porque tiene {len(asset.risks)} riesgos vinculados."
        )

    db.delete(asset)
    db.commit()

    record_audit_log(
        db, module="Activos", action="DELETE_ASSET",
        username=admin.username, user_id=admin.id,
        entity_name="Asset", entity_id=asset_id, ip_address=get_client_ip(request)
    )
    return {"message": "Activo eliminado correctamente."}
