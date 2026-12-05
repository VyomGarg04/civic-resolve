# Evaluation Results — CIVICRESOLVE

## Functional & Architectural Evaluation
1. **Multimodal Intake & Validation:** Verified via `test_intake.py` and `test_ai_extraction.py`. Invalid extensions (`.exe`, `.ogg`), empty payloads, and oversized files are rejected cleanly (`400`/`413`).
2. **Nexus AI Integration (Live Verification):**
   - Verified `nova-micro` (structured JSON classification), `gemma-4-e2b` (vision), `llama3-8b-instruct`, `mistral-7b-instruct`, and `polly-standard` (TTS audio synthesis, 18,225 bytes MP3 generated in live check) on `https://nexusapi.navigatelabs.ai/v1`.
   - Observed upstream gateway key/credit errors on `gemini-3.1-flash-lite` (402), `gpt-4o` (403), and `text-embedding-3-small` (401); mitigated via modular model configuration and deterministic local n-gram embedding fallback.
3. **Duplicate Detection Precision:** Verified via `test_duplicates.py` and `test_demo_scenario.py`. Same-ward, same-category complaints within 7 days and 250m proximity are flagged as `pending` suggestions; different categories, different wards, and complaints >7 days apart are excluded; zero auto-merges occur.
4. **Workflow & Security Enforcement:**
   - Direct transition to `Resolved` without evidence + officer verification is blocked (`400`).
   - Separation of duties prevents Department Field Staff (`staff`) from approving their own work (`403`).
   - Strict row-level isolation blocks cross-citizen (`403`) and cross-ward officer (`403`) access, and hides internal officer remarks from citizens.
