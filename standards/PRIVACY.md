# Standard: Multi-Jurisdiction Privacy & Data Protection (Privacy-by-Design)

## 1. Core Philosophy: Strictest-Common-Denominator Baseline
Personal data protection laws vary across regions (**EU GDPR & ePrivacy**, **UK GDPR & PECR**, **US CCPA/CPRA**, **152-FZ**). Rather than writing fragile, divergent codebases, this framework enforces a unified **Privacy-by-Design** baseline governed by `config/privacy-policy.json` and validated by `scripts/validate_privacy.py`.

---

## 2. Jurisdiction-to-Engineering Mapping Matrix

| Regulation & Scope | Legal Mandate | Mandatory Engineering Control |
| :--- | :--- | :--- |
| **EU GDPR & ePrivacy Directive** | Opt-in prior to non-essential cookies/trackers; Art. 15/17/20 DSAR; Art. 5 minimization & storage limitation; Art. 30 RoPA; 72h breach notification; cross-border SCCs/DPA. | `cookieMode: "opt-in"` (no pre-checked boxes); `/export_data` (JSON portability) & `/forget` (hard delete); bounded TTLs; PII log redaction; `templates/privacy/ROPA_AND_SUBPROCESSORS.md`. |
| **UK GDPR & PECR** | Same core rights as EU GDPR plus UK IDTA transfer mechanism and ICO transparency notices. | Same DSAR, Opt-In cookie banner, and finite retention controls; IDTA/UK Addendum recorded in RoPA. |
| **US CCPA / CPRA** | Right to Know/Delete/Correct; Right to Opt-Out of Sale/Sharing; Limit Sensitive PI; honor browser Global Privacy Control (`GPC`). | `honorGpcSignal: true` (honor HTTP `Sec-GPC: 1` and `navigator.globalPrivacyControl`); `doNotSellOrShareSupport: true`; JSON DSAR export & delete. |
| **152-FZ (RF)** | Primary database residency in operator jurisdiction (Art. 18(5)); purpose-bound explicit consent; timely erasure. | Local/VPS database residency (`primaryStorageResidency != "unspecified"`); `recordConsentProof: true`; transient in-memory media processing; `/forget` & `/clear`. |

---

## 3. Mandatory Technical Controls by Layer

### A. Backend & APIs (Python / FastAPI / Bots)
1. **PII Redaction in Logs & Alerts**:
   - Never log raw emails, phone numbers, payment cards, passports, SSNs, or IP addresses in plaintext.
   - Attach a redacting logging filter (`PIIRedactingFilter` / `mask_pii()`) to root logging and external crash/alert dispatchers.
2. **Data Subject Access Requests (DSAR)**:
   - Implement **Access & Portability**: export all user records as machine-readable JSON (`/export_data` or `GET /privacy/export`).
   - Implement **Erasure**: cascade hard deletion across operational tables and dialog stores (`/forget` or `DELETE /privacy/me`).
   - Implement **Transparency**: expose `/privacy` or `/privacy-policy` endpoint detailing collected fields, retention TTLs, and subprocessors.
3. **Bounded Retention (Storage Limitation)**:
   - Every table or store holding personal identifiers must define a finite TTL (`dialogMemoryTtlSeconds`, `auditLogRetentionDays`) and automated pruning.

### B. Frontend & Web (TypeScript / React)
1. **Opt-In Consent & ePrivacy**:
   - Block analytics, marketing pixels, and non-essential cookies until explicit user opt-in is recorded.
   - Never pre-check consent checkboxes; provide an equally prominent "Reject Non-Essential" action.
2. **Cookie Security**:
   - Session/auth cookies must specify `HttpOnly`, `Secure`, and `SameSite=Lax|Strict`.
3. **Global Privacy Control (CCPA/CPRA)**:
   - Read `navigator.globalPrivacyControl` on the client and `Sec-GPC: 1` on the server; treat a `1`/`true` signal as an automatic opt-out of data sale/sharing without prompting.

### C. Database (PostgreSQL / Supabase)
- Enable mandatory **Row Level Security (RLS)** on every user/tenant table (`standards/SUPABASE.md`).
- Scope queries to `auth.uid() = user_id` and store only the minimum attributes needed for the feature.

### D. External AI / LLM APIs
- Use paid/enterprise API tiers with zero model-training retention (`zeroModelTrainingApiTier: true`) and execute DPAs/SCCs with AI subprocessors.
- Process voice/video transiently in memory (`transientMediaProcessing: true`) and delete temporary buffers immediately after transcription.
- Document every external AI subprocessor in `ROPA_AND_SUBPROCESSORS.md`.

---

## 4. Automated Verification
```bash
make privacy    # Runs python3 scripts/validate_privacy.py
make validate   # Includes privacy policy + code scan gates
```
