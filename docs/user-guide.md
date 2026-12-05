# User Guide — CIVICRESOLVE

## 1. Citizen
- **Register / Sign In:** Register at `/register` (select Ward and preferred language: English, Kannada, or Hindi) or sign in at `/login`.
- **Dashboard (`/citizen`):** View KPIs, personal complaint table, and the neighborhood Leaflet map.
- **Submit Complaint (`/citizen/submit`):** Enter text, attach photos (`JPG`/`PNG`/`WEBP`), and/or attach voice recordings (`WAV`/`MP3`/`M4A`). Click on the map to pin coordinates.
- **Track & Reopen (`/citizen/track`, `/citizen/complaints/[id]`):** View status timeline, original transcripts, and officer-verified resolution photos. Use **Reopen Complaint** if an issue recurs.
- **Notifications (Top-Right Bell):** View text updates and play synthesized audio updates.

## 2. Department Field Staff (`/staff`)
- Sign in (`staff.sanitation@civicresolve.demo` / `DemoPass123!`).
- View complaints assigned to your department, click **Start Work (In Progress)**, and upload repair proof via **Send Verification Request** to forward to the Ward Officer.

## 3. Ward Grievance Officer (`/officer`)
- **Ward Dashboard (`/officer`):** Monitor ward KPIs, category/department charts, and the complaint queue.
- **Complaint Review (`/officer/complaints/[id]`):** Edit/verify AI-extracted fields and locations, assign departments, post public or internal remarks.
- **Duplicate Verification (`/officer/duplicates`):** Compare potential duplicates side-by-side and **Confirm & Merge** or **Reject**.
- **Department Assignment (`/officer/assign`):** Confirm suggested departments or manually reassign with reason.
- **Resolution Verification (`/officer/verify`):** Inspect repair evidence sent by Field Staff and **Approve & Mark Resolved** or **Reject Evidence**.

## 4. Administrator (`/admin`)
- Manage **Wards** (`/admin/wards`), **Departments** (`/admin/departments`), **Routing & Urgency Rules** (`/admin/routing`), **Users & Officers** (`/admin/users`), **Filtered Analytics** (`/admin/analytics`), and **Audit Logs** (`/admin/audit`).
