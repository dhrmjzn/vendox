"""Sign-in and identity."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.auth.dependencies import current_principal
from app.auth.security import (
    ROLE_VENDOR,
    Principal,
    create_access_token,
    token_ttl_seconds,
    verify_password,
)
from app.models.domain import PublicProfile
from app.repositories.provider import (
    get_audit_repository,
    get_profile_repository,
    get_vendor_repository,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=1, max_length=256)


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    profile: PublicProfile


def _public_profile(profile, vendor) -> PublicProfile:
    return PublicProfile(
        id=profile.id,
        role=profile.role,
        full_name=profile.full_name,
        preferred_language=profile.preferred_language,
        vendor_id=vendor.id if vendor else None,
        vendor_code=vendor.vendor_code if vendor else None,
    )


@router.post("/login", response_model=LoginResponse)
def login(req: LoginRequest) -> LoginResponse:
    profiles = get_profile_repository()
    vendors = get_vendor_repository()

    profile = profiles.get_by_username(req.username)

    # One message and one code for both "no such user" and "wrong password",
    # so the endpoint cannot be used to discover which accounts exist.
    if profile is None or not verify_password(req.password, profile.password_hash):
        logger.info("failed sign-in attempt for username=%r", req.username)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="That username and password do not match.",
        )

    vendor = vendors.get_by_profile(profile.id) if profile.role == ROLE_VENDOR else None
    if profile.role == ROLE_VENDOR and vendor is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No vendor record is linked to this account. Contact the committee office.",
        )

    principal = Principal(
        profile_id=profile.id,
        role=profile.role,
        full_name=profile.full_name,
        vendor_id=vendor.id if vendor else None,
    )

    get_audit_repository().record(
        entity_type="profile",
        entity_id=profile.id,
        action="SIGN_IN",
        performed_by=profile.id,
        payload={"role": profile.role},
    )

    return LoginResponse(
        access_token=create_access_token(principal),
        expires_in=token_ttl_seconds(),
        profile=_public_profile(profile, vendor),
    )


@router.get("/me", response_model=PublicProfile)
def me(principal: Principal = Depends(current_principal)) -> PublicProfile:
    profile = get_profile_repository().get(principal.profile_id)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="This account no longer exists."
        )
    vendor = get_vendor_repository().get(principal.vendor_id) if principal.vendor_id else None
    return _public_profile(profile, vendor)
