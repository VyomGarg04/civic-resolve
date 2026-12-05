# API Documentation — CIVICRESOLVE (`/api/v1`)

Interactive OpenAPI/Swagger documentation is available at `/docs` on the running backend.

## Authentication (`/api/v1/auth`)
- `GET /auth/wards` — Public list of municipal wards.
- `POST /auth/register` — Citizen registration (rate-limited `10/min`).
- `POST /auth/login` — Email/password login returning JWT access & refresh tokens (`20/min`).
- `POST /auth/refresh` — Refresh access token.
- `GET /auth/me` — Current authenticated user profile.
- `PATCH /auth/me` — Update own name, phone, preferred language (`en`/`kn`/`hi`), or address.

## Complaints (`/api/v1/complaints`)
- `GET /complaints/categories` — Active complaint categories.
- `GET /complaints/map` — PII-free geo-located markers (supports `category_id`, `ward_id`, `status`).
- `POST /complaints` — Citizen-only multimodal submission (`multipart/form-data`, `15/min`).
- `GET /complaints` — Role-scoped listing (Citizen: own; Staff: department; Officer: ward; Admin: all).
- `GET /complaints/{id}` — Role-scoped detail view (internal remarks hidden from citizens).
- `POST /complaints/{id}/reopen` — Citizen reopen workflow for `Resolved`/`Rejected` cases.

## Department Field Staff (`/api/v1/staff`)
- `POST /staff/complaints/{id}/start-work` — Move `Assigned`/`Reopened` → `In Progress`.
- `POST /staff/complaints/{id}/resolution-evidence` — Upload repair evidence & send verification request (`Awaiting Verification`).

## Ward Officer (`/api/v1/officer`)
- `GET /officer/departments` — List active departments.
- `GET /officer/duplicates` — Pending duplicate suggestions for officer's ward.
- `POST /officer/duplicates/{id}/confirm` — Confirm & merge into primary complaint.
- `POST /officer/duplicates/{id}/reject` — Reject duplicate suggestion.
- `PATCH /officer/complaints/{id}/review` — Edit/verify AI-extracted fields & location.
- `POST /officer/complaints/{id}/assign` — Confirm or manually reassign department & staff.
- `GET /officer/complaints/{id}/assignments` — Assignment history.
- `POST /officer/complaints/{id}/status` — Validated status transitions (direct `Resolved` blocked).
- `POST /officer/complaints/{id}/resolution-evidence` — Upload resolution evidence.
- `POST /officer/complaints/{id}/verify-resolution` — Approve (`Resolved`) or reject (`In Progress`) resolution evidence.
- `POST /officer/complaints/{id}/request-info` — Request additional info from affected citizens.

## Admin (`/api/v1/admin`), Analytics (`/api/v1/analytics`), Notifications (`/api/v1/notifications`)
- `GET/POST/PATCH /admin/users` — Manage users, staff, officers, and admins.
- `GET/POST /admin/wards`, `/admin/departments`, `/admin/categories`, `/admin/urgency-rules`
- `GET/POST/DELETE /admin/routing-rules`
- `GET /admin/audit-logs`
- `GET /analytics/citizen` | `/analytics/officer` | `/analytics/admin`
- `GET /notifications` & `PATCH /notifications/{id}/read`
