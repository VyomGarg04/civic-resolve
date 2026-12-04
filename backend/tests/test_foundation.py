import pytest
from fastapi.testclient import TestClient
from sqlalchemy import inspect
from sqlalchemy.orm import Session

from app.db.seed import seed_database
from app.models import (
    Citizen,
    Complaint,
    ComplaintCategory,
    Department,
    DuplicateSuggestion,
    Officer,
    Ward,
)
from app.services.storage_service import StorageService


def test_all_tables_exist(db_session: Session) -> None:
    inspector = inspect(db_session.bind)
    tables = set(inspector.get_table_names())
    expected = {
        "roles",
        "users",
        "citizens",
        "officers",
        "administrators",
        "wards",
        "departments",
        "complaint_categories",
        "routing_rules",
        "urgency_rules",
        "complaints",
        "complaint_submissions",
        "uploaded_evidence",
        "complaint_locations",
        "duplicate_suggestions",
        "complaint_merges",
        "complaint_assignments",
        "complaint_status_history",
        "resolution_evidence",
        "notifications",
        "audit_logs",
    }
    assert expected.issubset(tables)


def test_seed_database_and_idempotency(db_session: Session) -> None:
    summary = seed_database(db_session)
    assert summary["wards"] == 3
    assert summary["departments"] == 6
    assert summary["officers"] == 6
    assert summary["citizens"] == 20
    assert summary["complaints"] == 32

    assert db_session.query(Ward).count() == 3
    assert db_session.query(Department).count() == 6
    assert db_session.query(Officer).count() == 6
    assert db_session.query(Citizen).count() == 20
    assert db_session.query(Complaint).count() == 32
    assert db_session.query(ComplaintCategory).count() == 8
    assert db_session.query(DuplicateSuggestion).count() == 1

    # Running seed_database a second time must be idempotent
    second = seed_database(db_session)
    assert second["status"] == 0
    assert db_session.query(Complaint).count() == 32


def test_health_endpoint(client: TestClient) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["app"] == "CIVICRESOLVE"


def test_storage_service_save_and_traversal_guard(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("LOCAL_STORAGE_PATH", str(tmp_path))
    from app.core.config import get_settings

    get_settings.cache_clear()
    storage = StorageService()
    key, url, checksum = storage.save_bytes(b"hello evidence", "evidence", ".txt")
    assert key.startswith("evidence/")
    assert url.startswith("/storage/evidence/")
    assert len(checksum) == 64
    resolved = storage.resolve_local_path(key)
    assert resolved.read_bytes() == b"hello evidence"

    with pytest.raises(ValueError):
        storage.resolve_local_path("../../etc/passwd")
    get_settings.cache_clear()
