"""User and Role Management API router."""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User, Role, Permission
from app.schemas.auth import UserResponse, UserCreate, UserUpdate, RoleResponse
from app.dependencies import require_role
from app.security import hash_password

router = APIRouter(prefix="/users", tags=["Usuarios y Roles"])


@router.get("", response_model=List[UserResponse])
def list_users(
    db: Session = Depends(get_db),
    admin: User = Depends(require_role(["Administrador"]))
):
    """List all registered users (Admin only)."""
    users = db.query(User).all()
    return [UserResponse.model_validate(u) for u in users]


@router.post("", response_model=UserResponse)
def create_user(
    user_in: UserCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_role(["Administrador"]))
):
    """Create a new user with assigned roles."""
    if db.query(User).filter(User.username == user_in.username).first():
        raise HTTPException(status_code=400, detail="El nombre de usuario ya está registrado.")
    if db.query(User).filter(User.email == user_in.email).first():
        raise HTTPException(status_code=400, detail="El correo electrónico ya está registrado.")

    new_user = User(
        username=user_in.username,
        email=user_in.email,
        full_name=user_in.full_name,
        hashed_password=hash_password(user_in.password),
        department=user_in.department,
        position=user_in.position
    )

    # Assign roles
    if user_in.role_names:
        roles = db.query(Role).filter(Role.name.in_(user_in.role_names)).all()
        new_user.roles = roles

    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return UserResponse.model_validate(new_user)


@router.put("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: str,
    user_in: UserUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_role(["Administrador"]))
):
    """Update user information and roles."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")

    if user_in.email is not None:
        user.email = user_in.email
    if user_in.full_name is not None:
        user.full_name = user_in.full_name
    if user_in.department is not None:
        user.department = user_in.department
    if user_in.position is not None:
        user.position = user_in.position
    if user_in.is_active is not None:
        user.is_active = user_in.is_active

    if user_in.role_names is not None:
        roles = db.query(Role).filter(Role.name.in_(user_in.role_names)).all()
        user.roles = roles

    db.commit()
    db.refresh(user)
    return UserResponse.model_validate(user)


@router.get("/roles", response_model=List[RoleResponse])
def list_roles(db: Session = Depends(get_db)):
    """List all available system roles and permissions."""
    roles = db.query(Role).all()
    return [RoleResponse.model_validate(r) for r in roles]
