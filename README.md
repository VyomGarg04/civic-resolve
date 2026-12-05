# CIVICRESOLVE — AI-Powered Citizen Grievance Triage and Resolution Tracking Assistant

**Problem Statement:** PS 24 · **Domain:** Smart Governance & Citizen Services

CIVICRESOLVE is a full-stack, multimodal citizen grievance management platform that enables citizens to report civic issues via typed text, photographs, and regional-language voice recordings (English, Kannada, and Hindi). It uses the **Nexus AI Platform** for structured extraction and classification, detects potential duplicates within a 7-day window without auto-merging, routes cases using database-driven rules, enforces separation of duties between **Department Field Staff** and **Ward Grievance Officers**, and requires verified resolution evidence before closing any complaint.

---

## Live Links & Repository
- **GitHub Repository:** https://github.com/VyomGarg04/civic-resolve
- **Deployed Frontend (Vercel):** https://civic-resolve-delta.vercel.app
- **Deployed Backend (Render):** https://civicresolve-backend-7eu5.onrender.com

---

## Core Features
1. **Multimodal Complaint Intake:** Supports typed text, images (`JPG`, `JPEG`, `PNG`, `WEBP`), and voice recordings (`WAV`, `MP3`, `M4A`) in English, Kannada, and Hindi, with Leaflet click-to-pin coordinates.
2. **Nexus AI Triage & Classification:** Extracts structured fields (title, description, category, landmark, urgency indicators) via `nova-micro` and `gemma-4-e2b`, preserving original transcripts and visual uncertainty notes. Prompts wrap citizen inputs in `<untrusted_citizen_input>` delimiters and never hardcode department names.
3. **7-Day Duplicate Detection & Officer Confirmation:** Scores candidates using semantic cosine similarity, lexical/landmark overlap, and Haversine distance. Never auto-merges; officers compare pairs side-by-side and confirm or reject merges while preserving all original citizen submissions and evidence.
4. **Configurable Department Routing & Urgency Rules:** Database-driven `routing_rules` and `urgency_rules` managed from the Admin dashboard, with full assignment/reassignment audit history.
5. **Separation-of-Duties Resolution Gate:**
   - **Department Field Staff (`staff`):** Starts work (`In Progress`) and uploads repair proof to send a verification request (`Awaiting Verification`).
   - **Ward Grievance Officer (`officer`):** Reviews proof and approves (`Resolved`) or rejects (`In Progress`). Direct closure without evidence and officer verification is blocked (`400 Bad Request`).
   - **Citizen (`citizen`):** Views resolution proof and can reopen (`Reopened`) if the issue persists.
6. **Grounded Notifications & Audio Updates:** In-app, text, and synthesized MP3 audio updates (`polly-standard`) delivered to all affected citizens (including merged-complaint citizens) across 7 lifecycle events.
7. **Role-Specific Dashboards & Maps:** Dedicated portals for Citizens, Department Field Staff, Ward Officers, and Administrators with Recharts analytics and Leaflet OpenStreetMap visualization.

---

## Technology Stack
- **Frontend:** Next.js 15 (App Router), TypeScript, Tailwind CSS, Recharts, Leaflet, Lucide Icons
- **Backend:** Python 3.12+, FastAPI, SQLAlchemy 2.0, Alembic, Pydantic v2, SlowAPI
- **Database:** PostgreSQL
- **AI Inference:** Nexus AI Platform (`nova-micro`, `gemma-4-e2b`, `whisper-1`, `text-embedding-3-small`, `polly-standard`)
- **Testing:** Pytest (26 automated unit & integration tests)

---

## Architecture & Database Design
See [docs/architecture.md](docs/architecture.md) and [docs/database-schema.md](docs/database-schema.md) for the complete system diagram and 22-table normalized PostgreSQL schema (`roles`, `users`, `citizens`, `officers`, `staff_members`, `administrators`, `wards`, `departments`, `complaint_categories`, `routing_rules`, `urgency_rules`, `complaints`, `complaint_submissions`, `uploaded_evidence`, `complaint_locations`, `duplicate_suggestions`, `complaint_merges`, `complaint_assignments`, `complaint_status_history`, `resolution_evidence`, `notifications`, `audit_logs`).

---

## Local Installation & Running

### Prerequisites
- Python 3.11+ and `uv`
- Node.js 20+ and `npm`
- Docker Desktop (or local PostgreSQL 16+)

### 1. Start PostgreSQL
```powershell
docker compose up -d
```

### 2. Backend Setup
```powershell
cd backend
uv venv
uv pip install -e ".[dev]"
copy .env.example .env
# Edit backend/.env with your NEXUS_API_KEY and DATABASE_URL
.venv\Scripts\alembic.exe upgrade head
.venv\Scripts\python.exe -m app.db.seed
.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

### 3. Frontend Setup
```powershell
cd frontend
npm install
copy .env.example .env.local
npm run dev
```
Open `http://localhost:3000`.

---

## Environment Configuration
- **Backend (`backend/.env`):** `DATABASE_URL`, `JWT_SECRET_KEY`, `NEXUS_BASE_URL`, `NEXUS_API_KEY`, `NEXUS_TEXT_MODEL`, `NEXUS_VISION_MODEL`, `NEXUS_AUDIO_MODEL`, `NEXUS_EMBEDDING_MODEL`, `NEXUS_TTS_MODEL`, `FRONTEND_ORIGIN`, `STORAGE_BACKEND`, `LOCAL_STORAGE_PATH`, `MAX_UPLOAD_SIZE_MB`.
- **Frontend (`frontend/.env.local`):** `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_BACKEND_ORIGIN`.

---

## Testing
```powershell
# Backend (26 automated tests)
cd backend
.venv\Scripts\pytest.exe -v

# Frontend TypeScript check
cd frontend
.\node_modules\.bin\tsc.cmd --noEmit
```
See [docs/testing-report.md](docs/testing-report.md) for full test results.

---

## Demo Instructions (`demo-assets/`)
- Sample images and spoken audio files are provided in [demo-assets/](demo-assets/README.md).
- Seeded `[SYNTHETIC]` demo credentials (Password: `DemoPass123!`):
  - Citizen: `citizen1@civicresolve.demo`
  - Department Field Staff: `staff.sanitation@civicresolve.demo`
  - Ward Grievance Officer: `officer.ward1@civicresolve.demo`
  - Administrator: `admin@civicresolve.demo`
- Full walkthrough: [docs/demo-script.md](docs/demo-script.md).

---

## Deployment
- **Frontend:** Vercel (`Root Directory: frontend`, [frontend/vercel.json](frontend/vercel.json))
- **Backend:** Render / Railway (`Root Directory: backend`, [render.yaml](render.yaml), [backend/Dockerfile](backend/Dockerfile))
- **Database:** Hosted persistent PostgreSQL (Neon / Supabase / Render)

---

## Known Limitations
1. **Nexus AI Gateway Upstream Keys:** During live verification, `nova-micro`, `gemma-4-e2b`, `llama3-8b-instruct`, `mistral-7b-instruct`, and `polly-standard` succeeded, whereas `gemini-3.1-flash-lite` (402 credits depleted), `gpt-4o` (403), and `text-embedding-3-small` / `gpt-5-nano` / `claude-haiku-5-5` (401 upstream provider keys) returned gateway errors. CIVICRESOLVE defaults to `nova-micro`, `gemma-4-e2b`, and `polly-standard`, with deterministic local n-gram embedding fallback when the upstream embedding endpoint is unavailable.
2. **Free-Tier Ephemeral Filesystem:** On Render's free tier without a persistent disk, uploaded evidence files in `./storage` reset on container restart; attaching a persistent volume or S3-compatible object storage is recommended for production.
