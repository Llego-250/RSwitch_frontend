"""Server-side RBAC matrix, mirrored in src/lib/roles.ts (SRS §12.1)."""

from typing import Optional

from fastapi import Depends, HTTPException, Request

from app.core.errors import CodedHTTPException
from app.core.security import FORBIDDEN, SAFE_METHODS, get_current_user, get_principal, granted_scopes
from app.models.enums import UserRole
from app.models.user import User

C, M, T = UserRole.compliance, UserRole.management, UserRole.technical

CAPS: dict[str, frozenset[UserRole]] = {
    "dashboard.view": frozenset({C, M, T}),
    "integrations.view": frozenset({C, M, T}),
    "integrations.manage": frozenset({T}),
    "integrations.upload": frozenset({C, T}),  # upload on behalf of a participant
    "pipelines.view": frozenset({C, M, T}),
    "pipelines.manage": frozenset({T}),
    "mapping.view": frozenset({T}),  # REQ-MAP-009 over §12.1
    "mapping.manage": frozenset({T}),
    "participant360.view": frozenset({C, M, T}),
    "participant360.notes": frozenset({C}),  # REQ-P360-014
    "participant360.risk_methodology": frozenset({C, M, T}),  # REQ-P360-009 "authorized users"
    "governance.view": frozenset({C, M, T}),
    "governance.manage": frozenset({C}),  # REQ-GOV-011
    "compliance.view": frozenset({C, M, T}),
    "compliance.manage": frozenset({C}),
    "compliance.upload": frozenset({C, T}),
    "ai.view": frozenset({C, M, T}),
    "ai.manage": frozenset({C}),  # REQ-AI-006 over §12.1
    "ai.alerts.transition": frozenset({C}),
    "inclusion.view": frozenset({C, M, T}),
    "inclusion.manage": frozenset({C}),
    "reports.view": frozenset({C, M, T}),
    "reports.generate": frozenset({C, T}),  # §14.2 over §12.1, narrowed per report
    "reports.schedule": frozenset({C}),
    "notifications.view": frozenset({C, M, T}),
    "notifications.manage": frozenset({T}),
    "users.manage": frozenset({T}),
    "settings.view": frozenset({M, T}),
    "settings.manage": frozenset({T}),
    "audit.view": frozenset({C, T}),
}

# Least-privilege grants for machine clients such as n8n.
API_KEY_SCOPES: dict[str, str] = {
    "compliance:read": "Read compliance deadlines and document status",
    "reports:generate": "Generate and download the Option 1 audit reports",
    "audit:verify": "Verify the audit log hash chain",
}


def has_cap(user: User, cap: str) -> bool:
    return user.role in CAPS[cap]


def _scope_allows(scope: Optional[str], granted: frozenset[str], method: str) -> bool:
    if scope is None or scope not in granted:
        return False
    return method in SAFE_METHODS or not scope.endswith(":read")


def require_cap(cap: str, scope: Optional[str] = None):
    """Scoped keys are refused where no scope is declared."""
    if cap not in CAPS:
        raise KeyError(f"Unknown capability {cap}")
    if scope is not None and scope not in API_KEY_SCOPES:
        raise KeyError(f"Unknown scope {scope}")

    def dependency(request: Request, principal: User = Depends(get_principal)) -> User:
        granted = granted_scopes(request)
        if granted is None:
            if not has_cap(principal, cap):
                raise HTTPException(status_code=403, detail=FORBIDDEN)
        elif not _scope_allows(scope, granted, request.method):
            raise CodedHTTPException(403, FORBIDDEN, "insufficient_scope")
        return principal

    return dependency


def require_staff(current_user: User = Depends(get_current_user)) -> User:
    """Any signed-in user. Prefer require_cap with the module's .view cap."""
    return current_user


require_uploader = require_cap("integrations.upload")
require_admin = require_cap("users.manage")


def require_roles(*roles: UserRole):
    """Exact role check (no implicit Technical bypass). Prefer require_cap."""

    def dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in roles:
            raise HTTPException(status_code=403, detail=FORBIDDEN)
        return current_user

    return dependency
