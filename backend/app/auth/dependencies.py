"""Authorization guards.

Two separate questions, deliberately kept apart:

- *Authentication* - is the token real? (``current_principal``)
- *Authorization* - may this caller touch this specific record?
  (``require_committee``, ``vendor_scope``, ``authorize_vendor_access``)

Role checks alone do not prevent one vendor reading another's record: both
callers hold a valid vendor token, so only an ownership check on the resource
itself closes that gap. Every route returning vendor-scoped data must go
through :func:`authorize_vendor_access`.
"""

from __future__ import annotations

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.auth.security import (
    ROLE_COMMITTEE,
    ROLE_VENDOR,
    InvalidToken,
    Principal,
    decode_token,
)
from app.models.domain import Vendor
from app.repositories.provider import get_vendor_repository

# auto_error=False so a missing header yields our 401 with a useful message
# rather than FastAPI's bare 403.
_bearer = HTTPBearer(auto_error=False)

_UNAUTHENTICATED = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Sign in to continue.",
    headers={"WWW-Authenticate": "Bearer"},
)


def current_principal(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> Principal:
    if credentials is None or not credentials.credentials:
        raise _UNAUTHENTICATED
    try:
        return decode_token(credentials.credentials)
    except InvalidToken:
        # The reason is logged, not returned: distinguishing "expired" from
        # "tampered" tells an attacker more than it tells a user.
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Your session has expired or is not valid. Please sign in again.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None


def require_committee(
    principal: Principal = Depends(current_principal),
) -> Principal:
    if principal.role != ROLE_COMMITTEE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This action is restricted to committee members.",
        )
    return principal


def require_vendor(principal: Principal = Depends(current_principal)) -> Principal:
    if principal.role != ROLE_VENDOR:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This action is available to vendor accounts.",
        )
    return principal


def authorize_vendor_access(principal: Principal, vendor: Vendor) -> Vendor:
    """Confirm this caller may see this vendor's private record.

    Committee members may read any vendor. A vendor may read exactly one: their
    own, matched on the profile the token was issued for. Matching on the URL
    identifier instead would be no protection at all, since that is precisely
    what an attacker controls.
    """
    if principal.is_committee:
        return vendor
    if principal.is_vendor and vendor.profile_id == principal.profile_id:
        return vendor
    # 404 rather than 403: confirming the record exists would let a caller
    # enumerate vendor codes.
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vendor not found.")


def resolve_vendor_or_404(identifier: str) -> Vendor:
    """Look up a vendor by id or vendor code, before any access decision."""
    vendors = get_vendor_repository()
    vendor = vendors.get(identifier) or vendors.get_by_code(identifier)
    if vendor is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vendor not found.")
    return vendor


def vendor_scope(principal: Principal = Depends(current_principal)) -> Vendor:
    """The vendor record the caller is acting as. Vendors only."""
    if not principal.is_vendor or not principal.vendor_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This action is available to vendor accounts.",
        )
    vendor = get_vendor_repository().get(principal.vendor_id)
    if vendor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No vendor record is linked to this account.",
        )
    return vendor


__all__ = [
    "ROLE_COMMITTEE",
    "ROLE_VENDOR",
    "Principal",
    "authorize_vendor_access",
    "current_principal",
    "require_committee",
    "require_vendor",
    "resolve_vendor_or_404",
    "vendor_scope",
]
