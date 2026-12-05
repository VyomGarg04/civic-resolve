export type RoleName = "citizen" | "staff" | "officer" | "admin";

export type ComplaintStatus =
  | "Submitted"
  | "Under Review"
  | "Assigned"
  | "In Progress"
  | "Resolution Submitted"
  | "Awaiting Verification"
  | "Resolved"
  | "Rejected"
  | "Reopened"
  | "On Hold";

export type PriorityLevel = "low" | "medium" | "high" | "critical";

export interface UserProfile {
  id: string;
  email: string;
  full_name: string;
  phone?: string | null;
  preferred_language: "en" | "kn" | "hi";
  role: RoleName;
  is_active: boolean;
  ward_id?: string | null;
  department_id?: string | null;
  designation?: string | null;
  address_summary?: string | null;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: UserProfile;
}

export interface Ward {
  id: string;
  code: string;
  name: string;
  center_lat?: number | null;
  center_lng?: number | null;
}

export interface Department {
  id: string;
  code: string;
  name: string;
  sla_hours: number;
}

export interface Category {
  id: string;
  slug: string;
  name: string;
  description?: string | null;
  default_priority: PriorityLevel;
}

export interface ComplaintLocation {
  address_text?: string | null;
  landmark?: string | null;
  latitude?: number | null;
  longitude?: number | null;
  location_source: string;
  is_verified: boolean;
}

export interface UploadedEvidence {
  id: string;
  submission_id: string;
  file_url: string;
  original_filename: string;
  mime_type: string;
  file_size_bytes: number;
  evidence_type: "image" | "audio" | "document";
  ai_visual_notes?: string | null;
  created_at: string;
}

export interface ComplaintSubmission {
  id: string;
  citizen_id: string;
  source_type: "text" | "image" | "voice" | "multimodal";
  raw_text?: string | null;
  original_transcript?: string | null;
  detected_language: string;
  submitted_at: string;
}

export interface StatusHistoryItem {
  id: string;
  from_status?: ComplaintStatus | null;
  to_status: ComplaintStatus;
  remarks?: string | null;
  is_internal: boolean;
  created_at: string;
}

export interface ResolutionEvidence {
  id: string;
  description: string;
  file_url: string;
  mime_type: string;
  verification_status: "pending" | "approved" | "rejected";
  rejection_reason?: string | null;
  verified_at?: string | null;
  created_at: string;
}

export interface ComplaintSummary {
  id: string;
  reference_code: string;
  title: string;
  description: string;
  status: ComplaintStatus;
  priority: PriorityLevel;
  category_id: string;
  ward_id?: string | null;
  department_id?: string | null;
  suggested_department_id?: string | null;
  officer_verified: boolean;
  merged_into_id?: string | null;
  created_at: string;
  updated_at: string;
  location?: ComplaintLocation | null;
}

export interface ComplaintDetail extends ComplaintSummary {
  ai_extracted_data?: Record<string, unknown> | null;
  ai_confidence?: number | null;
  assigned_staff_name?: string | null;
  resolved_at?: string | null;
  submissions: ComplaintSubmission[];
  evidence: UploadedEvidence[];
  status_history: StatusHistoryItem[];
  resolution_evidence: ResolutionEvidence[];
}

export interface MapMarker {
  id: string;
  reference_code: string;
  title: string;
  category_id: string;
  status: ComplaintStatus;
  priority: PriorityLevel;
  latitude: number;
  longitude: number;
  landmark?: string | null;
  ward_id?: string | null;
  created_at: string;
}

export interface DuplicateSuggestion {
  id: string;
  source_complaint_id: string;
  candidate_complaint_id: string;
  similarity_score: number;
  distance_meters?: number | null;
  match_reasons: string[];
  status: "pending" | "confirmed" | "rejected";
  reviewed_at?: string | null;
  created_at: string;
  source_complaint: ComplaintDetail;
  candidate_complaint: ComplaintDetail;
}

export interface AssignmentHistory {
  id: string;
  complaint_id: string;
  department_id: string;
  assigned_officer_id?: string | null;
  staff_name?: string | null;
  assignment_type: string;
  reason?: string | null;
  created_at: string;
}
