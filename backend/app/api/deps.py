"""Authentication, RBAC, and audit logging dependencies."""
from __future__ import annotations

from typing import Any, Callable, Dict, Optional

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.database import get_db
from app.database.models import AuditLog, Permission, User


def get_user_permissions(db: Session, role_id: Optional[str]) -> list[str]:
    if not role_id:
        return []
    perms = db.query(Permission).filter(Permission.role_id == role_id).all()
    return [p.code for p in perms]


def get_optional_user(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> Optional[Dict[str, Any]]:
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    token = authorization.split(" ", 1)[1].strip()
    try:
        payload = decode_access_token(token)
        username = payload.get("sub")
        user = db.query(User).filter(User.username == username, User.is_active.is_(True)).first()
        if not user:
            return None
        role_name = user.role.name if user.role else "viewer"
        perms = get_user_permissions(db, user.role_id)
        return {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "full_name": user.full_name,
            "role": role_name,
            "permissions": perms,
        }
    except Exception:
        return None


def get_current_user(
    user: Optional[Dict[str, Any]] = Depends(get_optional_user),
) -> Dict[str, Any]:
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Provide a valid Bearer JWT.",
        )
    return user


def require_permission(perm_code: str) -> Callable:
    def _checker(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
        perms = user.get("permissions", [])
        if "platform:admin" not in perms and perm_code not in perms:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing required permission: {perm_code}",
            )
        return user
    return _checker


def log_audit(db: Session, actor: str, action: str, resource: str, outcome: str = "success", details: Optional[Dict[str, Any]] = None) -> None:
    db.add(
        AuditLog(
            actor=actor,
            action=action,
            resource=resource,
            outcome=outcome,
            details=details or {},
        )
    )
    db.commit()
