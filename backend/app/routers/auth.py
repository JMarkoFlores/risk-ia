"""Authentication and Session Management API router."""
import uuid
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.config import settings
from app.security import verify_password, hash_password, create_access_token
from app.models.user import User, Session as UserSession
from app.schemas.auth import (
    LoginRequest, Token, UserResponse, PasswordChangeRequest,
    HeartbeatRequest, SessionResponse
)
from app.dependencies import get_current_user, get_client_ip
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/auth", tags=["Autenticación"])


@router.post("/login", response_model=Token)
def login(login_data: LoginRequest, request: Request, db: Session = Depends(get_db)):
    """Authenticate user with Argon2id and create auditable active session."""
    ip_addr = get_client_ip(request)
    user_agent = request.headers.get("User-Agent", "Unknown")

    user = db.query(User).filter(User.username == login_data.username).first()
    if not user or not verify_password(login_data.password, user.hashed_password):
        if user:
            user.failed_login_attempts += 1
            db.commit()
        record_audit_log(
            db, module="Autenticación", action="LOGIN_FAILED",
            username=login_data.username, ip_address=ip_addr, operation_result="FAILURE",
            details={"reason": "Credenciales inválidas"}
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario o contraseña incorrectos.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    if not user.is_active:
        record_audit_log(
            db, module="Autenticación", action="LOGIN_BLOCKED",
            username=user.username, user_id=user.id, ip_address=ip_addr, operation_result="BLOCKED",
            details={"reason": "Cuenta inactiva"}
        )
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cuenta inactiva.")

    # Reset failed attempts
    user.failed_login_attempts = 0
    token_jti = str(uuid.uuid4())
    expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    expires_at = datetime.now(timezone.utc) + expires_delta

    # Create active session
    new_session = UserSession(
        user_id=user.id,
        token_jti=token_jti,
        ip_address=ip_addr,
        user_agent=user_agent,
        active_module="Dashboard",
        expires_at=expires_at
    )
    db.add(new_session)
    db.commit()

    token_data = {
        "sub": user.id,
        "username": user.username,
        "roles": [r.name for r in user.roles],
        "jti": token_jti
    }
    access_token = create_access_token(token_data, expires_delta)

    record_audit_log(
        db, module="Autenticación", action="LOGIN_SUCCESS",
        username=user.username, user_id=user.id, ip_address=ip_addr,
        session_id=new_session.id, operation_result="SUCCESS"
    )

    return Token(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserResponse.model_validate(user)
    )


@router.post("/logout")
def logout(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Explicit logout and session revocation."""
    ip_addr = get_client_ip(request)
    session_jti = getattr(request.state, "session_jti", None)
    
    if session_jti:
        session_obj = db.query(UserSession).filter(UserSession.token_jti == session_jti).first()
        if session_obj:
            session_obj.is_revoked = True
            db.commit()

    record_audit_log(
        db, module="Autenticación", action="LOGOUT",
        username=current_user.username, user_id=current_user.id, ip_address=ip_addr,
        session_id=session_jti, operation_result="SUCCESS"
    )
    return {"message": "Sesión cerrada correctamente."}


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    """Retrieve currently authenticated user profile."""
    return UserResponse.model_validate(current_user)


@router.post("/heartbeat")
def session_heartbeat(
    heartbeat_data: HeartbeatRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Heartbeat and module transition tracking:
    Combines frontend tracking with backend session persistence.
    """
    session_jti = getattr(request.state, "session_jti", None)
    if session_jti:
        session_obj = db.query(UserSession).filter(UserSession.token_jti == session_jti).first()
        if session_obj:
            prev_module = session_obj.active_module
            session_obj.last_heartbeat = datetime.now(timezone.utc)
            session_obj.active_module = heartbeat_data.module
            db.commit()

            if prev_module != heartbeat_data.module:
                record_audit_log(
                    db, module=heartbeat_data.module, action="MODULE_ENTER",
                    username=current_user.username, user_id=current_user.id,
                    session_id=session_obj.id, ip_address=get_client_ip(request),
                    details={"from_module": prev_module, "to_module": heartbeat_data.module}
                )

    return {"status": "ok", "active_module": heartbeat_data.module}


@router.post("/change-password")
def change_password(
    pwd_data: PasswordChangeRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Change user password safely with Argon2id re-hashing."""
    if not verify_password(pwd_data.current_password, current_user.hashed_password):
        record_audit_log(
            db, module="Autenticación", action="PASSWORD_CHANGE_FAILED",
            username=current_user.username, user_id=current_user.id,
            ip_address=get_client_ip(request), operation_result="FAILURE"
        )
        raise HTTPException(status_code=400, detail="La contraseña actual no es correcta.")

    current_user.hashed_password = hash_password(pwd_data.new_password)
    db.commit()

    record_audit_log(
        db, module="Autenticación", action="PASSWORD_CHANGED",
        username=current_user.username, user_id=current_user.id,
        ip_address=get_client_ip(request), operation_result="SUCCESS"
    )
    return {"message": "Contraseña actualizada exitosamente."}
