# Database Schema — CIVICRESOLVE

All 22 tables use `UUID` primary keys (`uuid4`) and UTC-aware timestamps (`created_at`, `updated_at`).

## Entity Groups

### 1. Identity & Roles
- `roles`: `id`, `name` (`citizen`, `staff`, `officer`, `admin`), `description`
- `users`: `id`, `email` (unique), `password_hash`, `full_name`, `phone`, `preferred_language`, `role_id` (FK), `is_active`
- `citizens`: `id`, `user_id` (FK unique), `ward_id` (FK), `address_summary`
- `officers`: `id`, `user_id` (FK unique), `ward_id` (FK), `department_id` (FK), `designation`, `is_ward_officer`
- `staff_members`: `id`, `user_id` (FK unique), `department_id` (FK), `ward_id` (FK), `designation`
- `administrators`: `id`, `user_id` (FK unique), `title`

### 2. Municipal Configuration & Rules
- `wards`: `id`, `code` (unique), `name` (unique), `description`, `center_lat`, `center_lng`, `boundary_geojson`
- `departments`: `id`, `code` (unique), `name` (unique), `description`, `sla_hours`, `is_active`
- `complaint_categories`: `id`, `slug` (unique), `name` (unique), `description`, `default_priority`, `is_active`
- `routing_rules`: `id`, `category_id` (FK), `ward_id` (FK nullable), `department_id` (FK), `priority_override`, `rule_priority`, `is_active` (Unique: `category_id, ward_id`)
- `urgency_rules`: `id`, `name` (unique), `keywords` (JSONB), `category_id` (FK nullable), `resulting_priority`, `is_active`

### 3. Complaints & Immutable Submissions
- `complaints`: `id`, `reference_code` (unique), `title`, `description`, `category_id` (FK), `priority`, `status`, `ward_id` (FK), `department_id` (FK), `suggested_department_id` (FK), `assigned_officer_id` (FK), `assigned_staff_name`, `primary_citizen_id` (FK), `ai_extracted_data` (JSONB), `ai_confidence`, `officer_verified`, `merged_into_id` (self FK), `resolved_at`
- `complaint_submissions`: `id`, `complaint_id` (FK), `citizen_id` (FK), `source_type`, `raw_text`, `original_transcript`, `detected_language`, `ai_extraction_snapshot` (JSONB), `embedding_vector` (JSONB), `submitted_at`
- `uploaded_evidence`: `id`, `submission_id` (FK), `complaint_id` (FK), `file_url`, `file_key`, `original_filename`, `mime_type`, `file_size_bytes`, `evidence_type`, `ai_visual_notes`, `checksum_sha256`
- `complaint_locations`: `id`, `complaint_id` (FK unique), `address_text`, `landmark`, `latitude`, `longitude`, `location_source`, `is_verified`

### 4. Triage, Merging, Resolution & Auditing
- `duplicate_suggestions`: `id`, `source_complaint_id` (FK), `candidate_complaint_id` (FK), `similarity_score`, `distance_meters`, `match_reasons` (JSONB), `status`, `reviewed_by_user_id` (FK), `reviewed_at` (Unique: `source_complaint_id, candidate_complaint_id`)
- `complaint_merges`: `id`, `primary_complaint_id` (FK), `merged_complaint_id` (FK unique), `merged_by_officer_id` (FK), `merge_reason`, `merged_at`
- `complaint_assignments`: `id`, `complaint_id` (FK), `department_id` (FK), `assigned_officer_id` (FK), `staff_name`, `assigned_by_user_id` (FK), `assignment_type`, `reason`, `created_at`
- `complaint_status_history`: `id`, `complaint_id` (FK), `from_status`, `to_status`, `changed_by_user_id` (FK), `remarks`, `is_internal`, `created_at`
- `resolution_evidence`: `id`, `complaint_id` (FK), `submitted_by_user_id` (FK), `description`, `file_url`, `file_key`, `mime_type`, `verification_status`, `verified_by_user_id` (FK), `rejection_reason`, `verified_at`
- `notifications`: `id`, `user_id` (FK), `complaint_id` (FK), `event_type`, `title`, `message_text`, `audio_url`, `language`, `is_read`, `created_at`
- `audit_logs`: `id`, `actor_user_id` (FK), `action`, `entity_type`, `entity_id`, `old_values` (JSONB), `new_values` (JSONB), `ip_address`, `created_at`
