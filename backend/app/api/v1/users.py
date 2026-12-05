import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.api.v1.auth import build_user_profile
from app.core.security import hash_password, require_roles
from app.db.session import get_db
from app.models.enums import RoleName
from app.models.identity import Administrator, Citizen, Officer, Role, StaffMember, User
from app.models.municipal import Department, Ward
from app.schemas.auth import AdminCreateUserRequest, AdminUpdateUserRequest, UserProfile
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/admin/users", tags=["admin-users"])


@router.get("", response_model=list[UserProfile])
def list_users(
    role: RoleName | None = Query(default=None),
    current_admin: User = Depends(require_roles(RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> list[UserProfile]:
    """Admin-only: list all user accounts, optionally filtered by role."""
    query = db.query(User).options(
        joinedload(User.role),
        joinedload(User.citizen_profile),
        joinedload(User.officer_profile),
        joinedload(User.admin_profile),
    )
    if role is not None:
        query = query.join(User.role).filter(Role.name == role)
    users = query.order_by(User.created_at.desc()).all()
    return [build_user_profile(u) for u in users]


@router.post("", response_model=UserProfile, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: AdminCreateUserRequest,
    current_admin: User = Depends(require_roles(RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> UserProfile:
    """Admin-only: create a citizen, officer, or administrator account."""
    if db.query(User).filter(User.email == payload.email.lower()).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

    role_obj = db.query(Role).filter(Role.name == payload.role).first()
    if not role_obj:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Role not found")

    if payload.role == RoleName.OFFICER:
        if not payload.ward_id or not db.query(Ward).filter(Ward.id == payload.ward_id).first():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Valid ward_id is required for officers")
        if payload.department_id and not db.query(Department).filter(Department.id == payload.department_id).first():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")

    user = User(
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        phone=payload.phone.strip() if payload.phone else None,
        preferred_language=payload.preferred_language,
        role_id=role_obj.id,
        is_active=True,
    )
    db.add(user)
    db.flush()

    if payload.role == RoleName.CITIZEN:
        db.add(Citizen(user_id=user.id, ward_id=payload.ward_id))
    elif payload.role == RoleName.OFFICER:
        db.add(
            Officer(
                user_id=user.id,
                ward_id=payload.ward_id,
                department_id=payload.department_id,
                designation=payload.designation or "Ward Grievance Officer",
                is_ward_officer=payload.is_ward_officer,
            )
        )
    elif payload.role == RoleName.STAFF:
        if not payload.department_id or not db.query(Department).filter(Department.id == payload.department_id).first():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Valid department_id is required for staff")
        db.add(
            StaffMember(
                user_id=user.id,
                department_id=payload.department_id,
                ward_id=payload.ward_id,
                designation=payload.designation or "Field Engineer",
            )
        )
    elif payload.role == RoleName.ADMIN:
        db.add(Administrator(user_id=user.id, title=payload.designation or "System Administrator"))

    record_audit_log(
        db,
        actor_user_id=current_admin.id,
        action="admin_created_user",
        entity_type="user",
        entity_id=str(user.id),
        new_values={"email": user.email, "role": payload.role.value},
    )
    db.commit()
    db.refresh(user)
    return build_user_profile(user)


@router.patch("/{user_id}", response_model=UserProfile)
def update_user(
    user_id: uuid.UUID,
    payload: AdminUpdateUserRequest,
    current_admin: User = Depends(require_roles(RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> UserProfile:
    """Admin-only: activate/deactivate or update an account."""
    user = (
        db.query(User)
        .options(
            joinedload(User.role),
            joinedload(User.citizen_profile),
            joinedload(User.officer_profile),
            joinedload(User.staff_profile),
            joinedload(User.admin_profile),
        )
        .filter(User.id == user_id)
        .first()
    )
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    old_values = {"is_active": user.is_active, "full_name": user.full_name}
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.is_active is not None:
        user.is_active = payload.is_active

    if user.officer_profile:
        if payload.ward_id is not None:
            user.officer_profile.ward_id = payload.ward_id
        if payload.department_id is not None:
            user.officer_profile.department_id = payload.department_id
        if payload.designation is not None:
            user.officer_profile.designation = payload.designation

    record_audit_log(
        db,
        actor_user_id=current_admin.id,
        action="admin_updated_user",
        entity_type="user",
        entity_id=str(user.id),
        old_values=old_values,
        new_values={"is_active": user.is_active, "full_name": user.full_name},
    )
    db.commit()
    db.refresh(user)
    return build_user_profile(user)
