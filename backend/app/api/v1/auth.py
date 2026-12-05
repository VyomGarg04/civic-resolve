from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session, joinedload

from app.core.rate_limit import limiter
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.db.session import get_db
from app.models.enums import RoleName
from app.models.identity import Citizen, Role, User
from app.models.municipal import Ward
from app.schemas.auth import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserProfile,
    UserUpdateRequest,
    WardSummary,
)
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/auth", tags=["authentication"])


def build_user_profile(user: User) -> UserProfile:
    """Build a unified UserProfile response from a User and its role-specific profile."""
    ward_id = None
    department_id = None
    designation = None
    address_summary = None

    if user.citizen_profile:
        ward_id = user.citizen_profile.ward_id
        address_summary = user.citizen_profile.address_summary
    elif user.officer_profile:
        ward_id = user.officer_profile.ward_id
        department_id = user.officer_profile.department_id
        designation = user.officer_profile.designation
    elif user.staff_profile:
        ward_id = user.staff_profile.ward_id
        department_id = user.staff_profile.department_id
        designation = user.staff_profile.designation
    elif user.admin_profile:
        designation = user.admin_profile.title

    return UserProfile(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        phone=user.phone,
        preferred_language=user.preferred_language,
        role=user.role.name,
        is_active=user.is_active,
        ward_id=ward_id,
        department_id=department_id,
        designation=designation,
        address_summary=address_summary,
    )


@router.get("/wards", response_model=list[WardSummary])
def list_registration_wards(db: Session = Depends(get_db)) -> list[WardSummary]:
    """Public endpoint returning municipal wards for citizen registration."""
    wards = db.query(Ward).order_by(Ward.code.asc()).all()
    return [WardSummary.model_validate(w) for w in wards]


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("10/minute")
def register_citizen(
    request: Request,
    payload: RegisterRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Register a new citizen account and return JWT tokens."""
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    citizen_role = db.query(Role).filter(Role.name == RoleName.CITIZEN).first()
    if not citizen_role:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="System roles are not initialized",
        )

    if payload.ward_id:
        ward = db.query(Ward).filter(Ward.id == payload.ward_id).first()
        if not ward:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Selected ward not found")

    user = User(
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        phone=payload.phone.strip() if payload.phone else None,
        preferred_language=payload.preferred_language,
        role_id=citizen_role.id,
        is_active=True,
    )
    db.add(user)
    db.flush()

    citizen = Citizen(
        user_id=user.id,
        ward_id=payload.ward_id,
        address_summary=payload.address_summary.strip() if payload.address_summary else None,
    )
    db.add(citizen)
    record_audit_log(
        db,
        actor_user_id=user.id,
        action="citizen_registered",
        entity_type="user",
        entity_id=str(user.id),
        new_values={"email": user.email, "role": RoleName.CITIZEN.value},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(user)

    access_token = create_access_token(str(user.id), RoleName.CITIZEN.value)
    refresh_token = create_refresh_token(str(user.id))
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user=build_user_profile(user),
    )


@router.post("/login", response_model=TokenResponse)
@limiter.limit("20/minute")
def login(
    request: Request,
    payload: LoginRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Authenticate a user by email and password."""
    user = (
        db.query(User)
        .options(
            joinedload(User.role),
            joinedload(User.citizen_profile),
            joinedload(User.officer_profile),
            joinedload(User.staff_profile),
            joinedload(User.admin_profile),
        )
        .filter(User.email == payload.email.lower())
        .first()
    )
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated",
        )

    record_audit_log(
        db,
        actor_user_id=user.id,
        action="user_login",
        entity_type="user",
        entity_id=str(user.id),
        ip_address=request.client.host if request.client else None,
    )
    db.commit()

    access_token = create_access_token(str(user.id), user.role.name.value)
    refresh_token = create_refresh_token(str(user.id))
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user=build_user_profile(user),
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh_access_token(payload: RefreshRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Issue a new access token from a valid refresh token."""
    claims = decode_token(payload.refresh_token)
    if claims.get("type") != "refresh" or not claims.get("sub"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

    import uuid

    user = (
        db.query(User)
        .options(
            joinedload(User.role),
            joinedload(User.citizen_profile),
            joinedload(User.officer_profile),
            joinedload(User.staff_profile),
            joinedload(User.admin_profile),
        )
        .filter(User.id == uuid.UUID(claims["sub"]))
        .first()
    )
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account unavailable")

    return TokenResponse(
        access_token=create_access_token(str(user.id), user.role.name.value),
        refresh_token=create_refresh_token(str(user.id)),
        user=build_user_profile(user),
    )


@router.get("/me", response_model=UserProfile)
def get_me(current_user: User = Depends(get_current_user)) -> UserProfile:
    """Return the authenticated user's profile."""
    return build_user_profile(current_user)


@router.patch("/me", response_model=UserProfile)
def update_me(
    payload: UserUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserProfile:
    """Update the authenticated user's own profile preferences."""
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        current_user.phone = payload.phone.strip()
    if payload.preferred_language is not None:
        current_user.preferred_language = payload.preferred_language
    if payload.address_summary is not None and current_user.citizen_profile:
        current_user.citizen_profile.address_summary = payload.address_summary.strip()

    db.commit()
    db.refresh(current_user)
    return build_user_profile(current_user)
