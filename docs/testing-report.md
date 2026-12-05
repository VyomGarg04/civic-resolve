# Testing Report — CIVICRESOLVE

## Automated Backend Suite (`pytest -v`)
- **Command:** `cd backend; .venv\Scripts\pytest.exe -v`
- **Result:** **26 passed, 0 failed**

| Test Module | Tests | Coverage |
|---|---|---|
| `test_foundation.py` | 4 | All 22 tables, idempotent seeding (3 wards, 6 depts, 6 officers, 20 citizens, 32 complaints), `/health`, `StorageService` path-traversal guard |
| `test_auth.py` | 4 | Citizen registration, duplicate email 409, login/refresh, `/auth/me`, strict RBAC 403, account deactivation |
| `test_intake.py` | 3 | Text & multimodal submission, image/audio validation, citizen data isolation, PII-free map markers |
| `test_ai_extraction.py` | 4 | Multimodal extraction, transcript & uncertainty preservation, invalid category fallback, deterministic embeddings |
| `test_duplicates.py` | 2 | 7-day window, same-ward/category gates, geo+semantic scoring, no auto-merge, officer confirm/reject merge |
| `test_routing.py` | 3 | Auto-routing suggestion, urgency escalation, manual reassignment history, dynamic admin rule updates |
| `test_resolution.py` | 1 | State machine validation, blocked direct `Resolved`, missing/rejected evidence, approved closure, citizen reopen |
| `test_staff_workflow.py` | 1 | Department staff isolation, start-work, sending verification request, 403 separation-of-duties guard |
| `test_analytics.py` | 1 | Role-scoped citizen/officer/admin analytics and ward filtering |
| `test_notifications.py` | 1 | All 7 grounded notification events, audio URL persistence, 403 ownership guard |
| `test_security.py` | 1 | Cross-ward officer isolation and internal remarks hidden from citizens |
| `test_demo_scenario.py` | 1 | Full 5th Cross end-to-end integration scenario (text + image + Kannada voice + streetlight) |

## Frontend Verification
- **TypeScript (`cd frontend; .\node_modules\.bin\tsc.cmd --noEmit`):** **Passed (exit code 0)** across all 22+ App Router pages including `/staff`.

## Live Deployment Smoke Checks
- `GET https://civicresolve-backend-7eu5.onrender.com/health` → `200 OK` (`database: connected`)
- `OPTIONS https://civicresolve-backend-7eu5.onrender.com/api/v1/auth/login` → `200 OK` (`access-control-allow-origin: https://civic-resolve-delta.vercel.app`)
