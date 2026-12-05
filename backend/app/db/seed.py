"""Reproducible synthetic municipal dataset seeder for CIVICRESOLVE.

All seeded citizens, officers, and complaints are clearly labeled synthetic data
for demonstration and testing. Never uses real citizens' private data.
"""

from datetime import timedelta
import bcrypt
from sqlalchemy.orm import Session

from app.db.base import utc_now
from app.db.session import SessionLocal
from app.models import (
    Administrator,
    Citizen,
    Complaint,
    ComplaintAssignment,
    ComplaintCategory,
    ComplaintLocation,
    ComplaintStatusHistory,
    ComplaintSubmission,
    Department,
    DuplicateSuggestion,
    Officer,
    ResolutionEvidence,
    Role,
    RoutingRule,
    StaffMember,
    UrgencyRule,
    User,
    Ward,
)
from app.models.enums import (
    AssignmentType,
    ComplaintStatus,
    DuplicateStatus,
    LocationSource,
    PriorityLevel,
    RoleName,
    SourceType,
    VerificationStatus,
)


def _hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def seed_database(db: Session) -> dict[str, int]:
    """Populate the database idempotently with synthetic demonstration data."""
    if db.query(Role).count() > 0:
        return {"status": 0, "message": 1}

    demo_pw = _hash_password("DemoPass123!")
    now = utc_now()

    # 1. Roles
    roles = {
        RoleName.CITIZEN: Role(name=RoleName.CITIZEN, description="Citizen complainant role"),
        RoleName.STAFF: Role(name=RoleName.STAFF, description="Department field staff role"),
        RoleName.OFFICER: Role(name=RoleName.OFFICER, description="Ward grievance officer role"),
        RoleName.ADMIN: Role(name=RoleName.ADMIN, description="Municipal system administrator role"),
    }
    db.add_all(roles.values())
    db.flush()

    # 2. Wards (3 wards)
    wards_data = [
        ("W-01", "Indiranagar Ward (Ward 1)", "Synthetic Ward 1 covering 5th Cross & 100ft Road", 12.9784, 77.6408),
        ("W-02", "Jayanagar Ward (Ward 2)", "Synthetic Ward 2 covering 4th Block & South End", 12.9250, 77.5938),
        ("W-03", "Malleshwaram Ward (Ward 3)", "Synthetic Ward 3 covering 8th Cross & Sampige Road", 13.0035, 77.5710),
    ]
    wards: list[Ward] = []
    for code, name, desc, lat, lng in wards_data:
        w = Ward(code=code, name=name, description=desc, center_lat=lat, center_lng=lng)
        db.add(w)
        wards.append(w)
    db.flush()

    # 3. Departments (6 municipal departments)
    depts_data = [
        ("SAN", "Sanitation Department", "Drainage, sewage, and public sanitation", 24),
        ("WASTE", "Waste Management", "Garbage collection and solid waste disposal", 24),
        ("ELEC", "Electrical Department", "Streetlights and public electrical fixtures", 36),
        ("PWD", "Public Works Department", "Roads, potholes, footpaths, and public infrastructure", 72),
        ("WATER", "Water Department", "Drinking water supply and pipeline leaks", 24),
        ("GEN", "General Civic Cell", "Miscellaneous municipal grievances", 48),
    ]
    depts: dict[str, Department] = {}
    for code, name, desc, sla in depts_data:
        d = Department(code=code, name=name, description=desc, sla_hours=sla)
        db.add(d)
        depts[code] = d
    db.flush()

    # 4. Complaint Categories (8 predefined categories)
    cats_data = [
        ("drainage-sewage", "Drainage and sewage", PriorityLevel.HIGH, "SAN"),
        ("garbage-collection", "Garbage collection", PriorityLevel.MEDIUM, "WASTE"),
        ("streetlight-malfunction", "Streetlight malfunction", PriorityLevel.MEDIUM, "ELEC"),
        ("road-damage-potholes", "Road damage and potholes", PriorityLevel.HIGH, "PWD"),
        ("water-supply", "Water supply", PriorityLevel.HIGH, "WATER"),
        ("public-sanitation", "Public sanitation", PriorityLevel.MEDIUM, "SAN"),
        ("public-infrastructure", "Public infrastructure", PriorityLevel.MEDIUM, "PWD"),
        ("other-civic", "Other civic complaints", PriorityLevel.LOW, "GEN"),
    ]
    categories: dict[str, ComplaintCategory] = {}
    for slug, name, prio, dept_code in cats_data:
        c = ComplaintCategory(slug=slug, name=name, default_priority=prio, description=f"Category: {name}")
        db.add(c)
        categories[slug] = c
    db.flush()

    # 5. Routing Rules
    for slug, _, _, dept_code in cats_data:
        db.add(
            RoutingRule(
                category_id=categories[slug].id,
                ward_id=None,
                department_id=depts[dept_code].id,
                rule_priority=100,
                is_active=True,
            )
        )

    # 6. Urgency Rules
    db.add_all([
        UrgencyRule(
            name="Sewage Overflow Health Hazard",
            keywords=["overflowing", "sewage", "flooding", "manhole", "open drain"],
            category_id=categories["drainage-sewage"].id,
            resulting_priority=PriorityLevel.CRITICAL,
        ),
        UrgencyRule(
            name="Exposed Live Wire or Dark Junction",
            keywords=["sparking", "live wire", "highway", "main road", "school"],
            category_id=categories["streetlight-malfunction"].id,
            resulting_priority=PriorityLevel.HIGH,
        ),
        UrgencyRule(
            name="Contaminated or Zero Water Supply",
            keywords=["contaminated", "no water", "burst pipe"],
            category_id=categories["water-supply"].id,
            resulting_priority=PriorityLevel.CRITICAL,
        ),
    ])
    db.flush()

    # 7. Admin (1)
    admin_user = User(
        email="admin@civicresolve.demo",
        password_hash=demo_pw,
        full_name="[SYNTHETIC] Asha Kulkarni",
        phone="9900000001",
        preferred_language="en",
        role_id=roles[RoleName.ADMIN].id,
    )
    db.add(admin_user)
    db.flush()
    db.add(Administrator(user_id=admin_user.id, title="Chief Municipal Grievance Administrator"))

    # 8. Officers (6 officers across 3 wards)
    officers_spec = [
        ("officer.ward1@civicresolve.demo", "[SYNTHETIC] Rajesh Gowda", 0, "SAN", "Ward 1 Grievance Officer", True),
        ("officer.ward1b@civicresolve.demo", "[SYNTHETIC] Meera Nair", 0, "ELEC", "Ward 1 Electrical Inspector", False),
        ("officer.ward2@civicresolve.demo", "[SYNTHETIC] Vikram Rao", 1, "PWD", "Ward 2 Grievance Officer", True),
        ("officer.ward2b@civicresolve.demo", "[SYNTHETIC] Kavitha Shetty", 1, "WASTE", "Ward 2 Sanitation Officer", False),
        ("officer.ward3@civicresolve.demo", "[SYNTHETIC] Suresh Hegde", 2, "WATER", "Ward 3 Grievance Officer", True),
        ("officer.ward3b@civicresolve.demo", "[SYNTHETIC] Ananya Iyer", 2, "GEN", "Ward 3 Assistant Officer", False),
    ]
    officers: list[Officer] = []
    for idx, (email, name, w_idx, d_code, desig, is_ward) in enumerate(officers_spec):
        u = User(
            email=email,
            password_hash=demo_pw,
            full_name=name,
            phone=f"990000010{idx}",
            preferred_language="en",
            role_id=roles[RoleName.OFFICER].id,
        )
        db.add(u)
        db.flush()
        off = Officer(
            user_id=u.id,
            ward_id=wards[w_idx].id,
            department_id=depts[d_code].id,
            designation=desig,
            is_ward_officer=is_ward,
        )
        db.add(off)
        officers.append(off)
    db.flush()

    # 8b. Department Field Staff (2 synthetic staff accounts)
    staff_spec = [
        ("staff.sanitation@civicresolve.demo", "[SYNTHETIC] Ramesh Sanitation Crew", "SAN", 0, "Sanitation Field Engineer"),
        ("staff.electrical@civicresolve.demo", "[SYNTHETIC] Kiran Electrical Crew", "ELEC", 0, "Electrical Field Technician"),
    ]
    for idx, (email, name, d_code, w_idx, desig) in enumerate(staff_spec):
        su = User(
            email=email,
            password_hash=demo_pw,
            full_name=name,
            phone=f"990000020{idx}",
            preferred_language="en",
            role_id=roles[RoleName.STAFF].id,
        )
        db.add(su)
        db.flush()
        db.add(
            StaffMember(
                user_id=su.id,
                department_id=depts[d_code].id,
                ward_id=wards[w_idx].id,
                designation=desig,
            )
        )
    db.flush()

    # 9. Citizens (20 synthetic citizens)
    citizens: list[Citizen] = []
    langs = ["en", "kn", "hi"]
    for i in range(1, 21):
        u = User(
            email=f"citizen{i}@civicresolve.demo",
            password_hash=demo_pw,
            full_name=f"[SYNTHETIC] Citizen {i:02d}",
            phone=f"98000000{i:02d}",
            preferred_language=langs[i % 3],
            role_id=roles[RoleName.CITIZEN].id,
        )
        db.add(u)
        db.flush()
        cit = Citizen(
            user_id=u.id,
            ward_id=wards[(i - 1) % 3].id,
            address_summary=f"Synthetic House #{i * 12}, Cross {(i % 7) + 1}",
        )
        db.add(cit)
        citizens.append(cit)
    db.flush()

    # 10. Synthetic Complaints (32 complaints covering all categories, statuses, duplicates)
    sample_templates = [
        ("drainage-sewage", "Overflowing storm drain near 5th Cross", "Dirty sewage water overflowing onto 5th Cross pedestrian path.", 0, "SAN", ComplaintStatus.UNDER_REVIEW, PriorityLevel.HIGH, 12.9786, 77.6410, "5th Cross Junction"),
        ("drainage-sewage", "Water and sewage overflowing on 5th Cross", "Blocked drain causing sewage stagnation on 5th Cross road.", 0, "SAN", ComplaintStatus.SUBMITTED, PriorityLevel.HIGH, 12.9787, 77.6411, "Near 5th Cross Bakery"),
        ("streetlight-malfunction", "Broken streetlight on 5th Cross corner", "Pole #14 streetlight has been out for 3 nights.", 0, "ELEC", ComplaintStatus.ASSIGNED, PriorityLevel.MEDIUM, 12.9790, 77.6415, "5th Cross Corner"),
        ("garbage-collection", "Uncollected garbage pile at 12th Main", "Waste collection truck skipped 12th Main for 2 days.", 0, "WASTE", ComplaintStatus.IN_PROGRESS, PriorityLevel.MEDIUM, 12.9772, 77.6395, "12th Main Park Gate"),
        ("road-damage-potholes", "Deep pothole near bus stop", "Large water-filled pothole causing two-wheeler skids.", 1, "PWD", ComplaintStatus.RESOLUTION_SUBMITTED, PriorityLevel.HIGH, 12.9255, 77.5940, "4th Block Bus Stop"),
        ("water-supply", "Low water pressure in 8th Cross", "Morning water supply lasted only 15 minutes.", 2, "WATER", ComplaintStatus.RESOLVED, PriorityLevel.HIGH, 13.0038, 77.5715, "8th Cross Temple"),
        ("public-sanitation", "Public toilet maintenance needed", "Public restroom near market lacks water and cleaning.", 1, "SAN", ComplaintStatus.AWAITING_VERIFICATION, PriorityLevel.MEDIUM, 12.9261, 77.5929, "Jayanagar Complex"),
        ("public-infrastructure", "Broken footpath slabs on Sampige Road", "Pedestrian slabs are cracked and uneven.", 2, "PWD", ComplaintStatus.ON_HOLD, PriorityLevel.LOW, 13.0042, 77.5701, "Sampige Road"),
    ]

    created_complaints: list[Complaint] = []
    for idx in range(32):
        tpl = sample_templates[idx % len(sample_templates)]
        cat_slug, title, desc, w_idx, d_code, status, prio, lat, lng, landmark = tpl
        cit = citizens[idx % len(citizens)]
        off = officers[w_idx * 2]
        created_at = now - timedelta(days=(32 - idx) % 10, hours=idx % 12)
        suffix = f" (Case #{idx + 1})" if idx >= len(sample_templates) else ""

        comp = Complaint(
            reference_code=f"CR-2026-{idx + 1:04d}",
            title=f"[SYNTHETIC] {title}{suffix}",
            description=desc,
            category_id=categories[cat_slug].id,
            priority=prio,
            status=status,
            ward_id=wards[w_idx].id,
            department_id=depts[d_code].id if status != ComplaintStatus.SUBMITTED else None,
            suggested_department_id=depts[d_code].id,
            assigned_officer_id=off.id if status not in (ComplaintStatus.SUBMITTED,) else None,
            primary_citizen_id=cit.id,
            ai_extracted_data={
                "category": categories[cat_slug].name,
                "landmark": landmark,
                "urgency_indicators": ["synthetic_seed"],
                "synthetic": True,
            },
            ai_confidence=0.91,
            officer_verified=status != ComplaintStatus.SUBMITTED,
            resolved_at=now - timedelta(days=1) if status == ComplaintStatus.RESOLVED else None,
            created_at=created_at,
            updated_at=created_at,
        )
        db.add(comp)
        db.flush()
        created_complaints.append(comp)

        db.add(
            ComplaintSubmission(
                complaint_id=comp.id,
                citizen_id=cit.id,
                source_type=SourceType.TEXT,
                raw_text=desc,
                detected_language="en",
                submitted_at=created_at,
            )
        )
        db.add(
            ComplaintLocation(
                complaint_id=comp.id,
                address_text=f"{landmark}, {wards[w_idx].name}",
                landmark=landmark,
                latitude=lat + (idx * 0.0001),
                longitude=lng + (idx * 0.0001),
                location_source=LocationSource.USER_PIN,
                is_verified=True,
            )
        )
        db.add(
            ComplaintStatusHistory(
                complaint_id=comp.id,
                from_status=None,
                to_status=ComplaintStatus.SUBMITTED,
                changed_by_user_id=cit.user_id,
                remarks="Initial synthetic complaint submission",
                created_at=created_at,
            )
        )
        if status != ComplaintStatus.SUBMITTED:
            db.add(
                ComplaintAssignment(
                    complaint_id=comp.id,
                    department_id=depts[d_code].id,
                    assigned_officer_id=off.id,
                    assigned_by_user_id=off.user_id,
                    assignment_type=AssignmentType.OFFICER_CONFIRMED,
                    reason="Seeded department assignment",
                    created_at=created_at + timedelta(hours=1),
                )
            )
            db.add(
                ComplaintStatusHistory(
                    complaint_id=comp.id,
                    from_status=ComplaintStatus.SUBMITTED,
                    to_status=status,
                    changed_by_user_id=off.user_id,
                    remarks=f"Status progressed to {status.value}",
                    created_at=created_at + timedelta(hours=2),
                )
            )

        if status in (
            ComplaintStatus.RESOLUTION_SUBMITTED,
            ComplaintStatus.AWAITING_VERIFICATION,
            ComplaintStatus.RESOLVED,
        ):
            db.add(
                ResolutionEvidence(
                    complaint_id=comp.id,
                    submitted_by_user_id=off.user_id,
                    description="Field crew repaired the issue and cleared the site.",
                    file_url="/storage/demo/sample_resolution.jpg",
                    file_key="demo/sample_resolution.jpg",
                    mime_type="image/jpeg",
                    verification_status=(
                        VerificationStatus.APPROVED
                        if status == ComplaintStatus.RESOLVED
                        else VerificationStatus.PENDING
                    ),
                    verified_by_user_id=off.user_id if status == ComplaintStatus.RESOLVED else None,
                    verified_at=now - timedelta(days=1) if status == ComplaintStatus.RESOLVED else None,
                )
            )

    # Seed one pending duplicate suggestion between complaint 0 and complaint 1 (both 5th Cross drain)
    db.add(
        DuplicateSuggestion(
            source_complaint_id=created_complaints[1].id,
            candidate_complaint_id=created_complaints[0].id,
            similarity_score=0.89,
            distance_meters=18.5,
            match_reasons=[
                "Same ward (Indiranagar Ward)",
                "Same category (Drainage and sewage)",
                "Within 25m geographic proximity",
                "High description similarity on 5th Cross",
            ],
            status=DuplicateStatus.PENDING,
        )
    )

    db.commit()
    return {
        "wards": len(wards),
        "departments": len(depts),
        "officers": len(officers),
        "citizens": len(citizens),
        "complaints": len(created_complaints),
    }


if __name__ == "__main__":
    session = SessionLocal()
    try:
        summary = seed_database(session)
        print("Seed summary:", summary)
    finally:
        session.close()
