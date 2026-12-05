# 3-Minute Demo Script — CIVICRESOLVE

**Target Duration:** ~2 minutes 45 seconds  
**Assets Used:** `demo-assets/images/` and `demo-assets/audio/`

1. **[0:00–0:25] Landing & Overview:**
   - Open `https://civic-resolve-delta.vercel.app`. Briefly highlight the problem (duplicate municipal complaints, misrouting, unverified closures) and the 4-step citizen guide.
2. **[0:25–1:05] Multimodal Citizen Intake (5th Cross Scenario):**
   - Sign in as **Citizen** (`citizen1@civicresolve.demo` → `/citizen/submit`).
   - Submit Input 1 (typed `"Drain overflowing near 5th Cross"`, pin map).
   - Submit Input 2 (upload `demo-assets/images/overflowing_drain_5th_cross.png`).
   - Submit Input 3 (select Kannada, upload `demo-assets/audio/5th_cross_drain_kannada_romanized.mp3`).
   - Submit Input 4 (typed `"Broken streetlight on 5th Cross corner"`).
3. **[1:05–1:45] Ward Officer Triage, Duplicate Merge & Routing:**
   - Sign in as **Ward Officer** (`officer.ward1@civicresolve.demo` → `/officer`).
   - Open **Duplicate Verification** (`/officer/duplicates`): show the side-by-side 5th Cross drain comparison, similarity score, and click **Confirm & Merge** (preserving all original submissions).
   - Open **Department Assignment** (`/officer/assign`): confirm `Sanitation Department` for the primary drain case and `Electrical Department` for the streetlight case.
4. **[1:45–2:20] Separation-of-Duties Resolution Gate:**
   - Sign in as **Field Staff** (`staff.sanitation@civicresolve.demo` → `/staff`): click **Start Work**, upload `demo-assets/images/resolved_drain_clean.png`, and click **Send Verification Request**.
   - Sign back in as **Ward Officer** (`/officer/verify`): inspect the proof and click **Approve & Mark Resolved**.
5. **[2:20–2:45] Citizen Verification & Admin Analytics:**
   - Sign in as **Citizen** → click the top-right **Bell** icon to show the grounded resolution notification & audio player, and open the complaint to view resolution proof.
   - Briefly show **Admin Dashboard** (`/admin`) Recharts analytics and **Audit Logs** (`/admin/audit`).
