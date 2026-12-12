import re
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import check_pgvector_available, get_db
from app.core.security import (
    ALL_ROLES,
    ROLE_BUSINESS_ADMIN,
    ROLE_SUPER_ADMIN,
    CurrentContext,
    create_access_token,
    get_current_context,
    hash_password,
    require_roles,
    verify_password,
)
from app.models.core import Organization, OrganizationMember, Role, User
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    RegisterRequest,
    TeamMemberInvite,
    TeamMemberOut,
    UpdateOrganizationRequest,
    UpdateProfileRequest,
    UserProfile,
)
from app.services.seed_service import ensure_default_roles, seed_demo_organization

router = APIRouter(prefix="/api", tags=["Auth & Settings"])


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "org"


def _build_profile(user: User, org: Organization, role_name: str) -> UserProfile:
    return UserProfile(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        organization_id=org.id,
        organization_name=org.name,
        role=role_name,
        has_demo_data=org.has_demo_data,
    )


@router.post("/auth/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    existing = db.scalar(select(User).where(User.email == payload.email.lower()))
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    roles = ensure_default_roles(db)
    base_slug = _slugify(payload.organization_name)
    slug = base_slug
    counter = 1
    while db.scalar(select(Organization).where(Organization.slug == slug)):
        counter += 1
        slug = f"{base_slug}-{counter}"

    org = Organization(
        name=payload.organization_name.strip(),
        slug=slug,
        industry=payload.industry,
        has_demo_data=False,
    )
    db.add(org)
    db.flush()

    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        is_active=True,
    )
    db.add(user)
    db.flush()

    admin_role = roles[ROLE_BUSINESS_ADMIN]
    db.add(
        OrganizationMember(
            organization_id=org.id,
            user_id=user.id,
            role_id=admin_role.id,
        )
    )
    db.commit()

    token = create_access_token(user.id, org.id, admin_role.name, token_version=user.token_version)
    return AuthResponse(access_token=token, user=_build_profile(user, org, admin_role.name))


@router.post("/auth/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated.",
        )

    membership = db.execute(
        select(OrganizationMember, Organization, Role)
        .join(Organization, OrganizationMember.organization_id == Organization.id)
        .join(Role, OrganizationMember.role_id == Role.id)
        .where(OrganizationMember.user_id == user.id)
    ).first()
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User has no active organization membership.",
        )

    _, org, role = membership
    token = create_access_token(user.id, org.id, role.name, token_version=user.token_version)
    return AuthResponse(access_token=token, user=_build_profile(user, org, role.name))


@router.post("/auth/logout")
def logout(
    ctx: Annotated[CurrentContext, Depends(get_current_context)],
    db: Session = Depends(get_db),
):
    user = db.scalar(select(User).where(User.id == ctx.user_id))
    if user:
        user.token_version = (user.token_version or 1) + 1
        db.commit()
    return {"status": "logged_out", "user_id": ctx.user_id}


@router.get("/auth/me", response_model=UserProfile)
def get_me(
    ctx: Annotated[CurrentContext, Depends(get_current_context)],
    db: Session = Depends(get_db),
):
    org = db.scalar(select(Organization).where(Organization.id == ctx.organization_id))
    return _build_profile(ctx.user, org, ctx.role)


@router.patch("/auth/me", response_model=UserProfile)
def update_me(
    payload: UpdateProfileRequest,
    ctx: Annotated[CurrentContext, Depends(get_current_context)],
    db: Session = Depends(get_db),
):
    user = db.scalar(select(User).where(User.id == ctx.user_id))
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.new_password:
        if not payload.current_password or not verify_password(payload.current_password, user.hashed_password):
            raise HTTPException(status_code=400, detail="Current password is incorrect.")
        user.hashed_password = hash_password(payload.new_password)
    db.commit()
    db.refresh(user)
    org = db.scalar(select(Organization).where(Organization.id == ctx.organization_id))
    return _build_profile(user, org, ctx.role)


@router.post("/auth/demo-seed")
def seed_demo(
    ctx: Annotated[CurrentContext, Depends(require_roles(ROLE_BUSINESS_ADMIN, ROLE_SUPER_ADMIN))],
    reset: bool = False,
    db: Session = Depends(get_db),
):
    return seed_demo_organization(db, ctx.organization_id, user_id=ctx.user_id, reset=reset)


@router.get("/settings/organization")
def get_organization_settings(
    ctx: Annotated[CurrentContext, Depends(get_current_context)],
    db: Session = Depends(get_db),
):
    org = db.scalar(select(Organization).where(Organization.id == ctx.organization_id))
    return {
        "id": org.id,
        "name": org.name,
        "slug": org.slug,
        "industry": org.industry,
        "currency": org.currency,
        "tax_rate": org.tax_rate,
        "has_demo_data": org.has_demo_data,
        "created_at": org.created_at,
    }


@router.patch("/settings/organization")
def update_organization_settings(
    payload: UpdateOrganizationRequest,
    ctx: Annotated[CurrentContext, Depends(require_roles(ROLE_BUSINESS_ADMIN, ROLE_SUPER_ADMIN))],
    db: Session = Depends(get_db),
):
    org = db.scalar(select(Organization).where(Organization.id == ctx.organization_id))
    if payload.name is not None:
        org.name = payload.name.strip()
    if payload.industry is not None:
        org.industry = payload.industry.strip()
    if payload.currency is not None:
        org.currency = payload.currency.strip().upper()
    if payload.tax_rate is not None:
        org.tax_rate = payload.tax_rate
    db.commit()
    db.refresh(org)
    return {
        "id": org.id,
        "name": org.name,
        "slug": org.slug,
        "industry": org.industry,
        "currency": org.currency,
        "tax_rate": org.tax_rate,
        "has_demo_data": org.has_demo_data,
    }


@router.get("/settings/team", response_model=list[TeamMemberOut])
def list_team_members(
    ctx: Annotated[CurrentContext, Depends(get_current_context)],
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(User, Role, OrganizationMember)
        .join(OrganizationMember, OrganizationMember.user_id == User.id)
        .join(Role, OrganizationMember.role_id == Role.id)
        .where(OrganizationMember.organization_id == ctx.organization_id)
    ).all()
    return [
        TeamMemberOut(
            user_id=user.id,
            email=user.email,
            full_name=user.full_name,
            role=role.name,
            is_active=user.is_active,
            created_at=member.created_at,
        )
        for user, role, member in rows
    ]


@router.post("/settings/team", response_model=TeamMemberOut, status_code=status.HTTP_201_CREATED)
def add_team_member(
    payload: TeamMemberInvite,
    ctx: Annotated[CurrentContext, Depends(require_roles(ROLE_BUSINESS_ADMIN, ROLE_SUPER_ADMIN))],
    db: Session = Depends(get_db),
):
    if payload.role_name not in ALL_ROLES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid role. Allowed roles: {', '.join(ALL_ROLES)}",
        )
    roles = ensure_default_roles(db)
    existing_user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if existing_user:
        already_member = db.scalar(
            select(OrganizationMember).where(
                OrganizationMember.organization_id == ctx.organization_id,
                OrganizationMember.user_id == existing_user.id,
            )
        )
        if already_member:
            raise HTTPException(status_code=409, detail="User is already a member of this organization.")
        user = existing_user
    else:
        user = User(
            email=payload.email.lower(),
            full_name=payload.full_name.strip(),
            hashed_password=hash_password(payload.password),
            is_active=True,
        )
        db.add(user)
        db.flush()

    role = roles[payload.role_name]
    member = OrganizationMember(
        organization_id=ctx.organization_id,
        user_id=user.id,
        role_id=role.id,
    )
    db.add(member)
    db.commit()
    db.refresh(member)
    return TeamMemberOut(
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=role.name,
        is_active=user.is_active,
        created_at=member.created_at,
    )


@router.get("/settings/integrations")
def get_integrations_status(
    ctx: Annotated[CurrentContext, Depends(get_current_context)],
):
    settings = get_settings()
    return {
        "ai_provider": {
            "selected": settings.AI_PROVIDER,
            "active": settings.active_ai_provider,
            "gemini_configured": bool(settings.GOOGLE_API_KEY),
            "gemini_model": settings.GEMINI_MODEL,
            "openai_configured": bool(settings.OPENAI_API_KEY),
            "openai_model": settings.OPENAI_MODEL,
        },
        "database": {
            "engine": "PostgreSQL" if settings.is_postgres else "SQLite",
            "pgvector_enabled_setting": settings.PGVECTOR_ENABLED,
            "pgvector_extension_active": check_pgvector_available(),
        },
        "maps": {
            "provider": "Google Maps" if settings.GOOGLE_MAPS_API_KEY else "OpenStreetMap + OSRM",
            "google_maps_configured": bool(settings.GOOGLE_MAPS_API_KEY),
            "osrm_base_url": settings.OSRM_BASE_URL,
        },
        "observability": {
            "langsmith_configured": bool(settings.LANGSMITH_API_KEY),
            "tracing_enabled": settings.LANGCHAIN_TRACING_V2,
        },
    }
