# System Architecture — CIVICRESOLVE

## Overview
CIVICRESOLVE follows a decoupled client-server architecture:

1. **Presentation Layer (`frontend/`):** Next.js 15 App Router with TypeScript, Tailwind CSS, Recharts for analytics, and Leaflet (OpenStreetMap) for geo-visualization. Communicates with the backend exclusively via REST JSON and multipart form uploads over HTTPS.
2. **API & Security Layer (`backend/app/api/v1/`, `backend/app/core/`):** FastAPI with JWT authentication (`HS256`), `bcrypt` password hashing, `slowapi` rate limiting, and strict RBAC (`citizen`, `staff`, `officer`, `admin`).
3. **Domain Services Layer (`backend/app/services/`):**
   - `intake_service.py`: Validates multimodal uploads (extensions, MIME types, 10 MB limit, SHA-256 checksums) and creates immutable `ComplaintSubmission` records.
   - `ai/` (`nexus_client.py`, `intake_ai.py`, `embedding_ai.py`): Modular Nexus AI integration with `<untrusted_citizen_input>` prompt-injection delimiters and Pydantic output validation.
   - `duplicate_service.py`: 7-day window candidate pre-filtering + weighted semantic, lexical, and Haversine scoring; human-in-the-loop merge only.
   - `routing_service.py`: Database-driven `RoutingRule` and `UrgencyRule` evaluation.
   - `workflow_service.py`: Enforced lifecycle state machine with mandatory resolution evidence and officer verification gate.
   - `notification_service.py`: Grounded text + `polly-standard` audio notifications for all affected citizens (including merged cases).
   - `audit_service.py` & `storage_service.py`: Immutable audit logging and path-traversal-guarded file storage.
4. **Persistence Layer (`backend/app/models/`, `backend/alembic/`):** PostgreSQL with SQLAlchemy 2.0 ORM and Alembic migrations.
