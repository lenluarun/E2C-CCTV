# Privacy and Governance Policy

The IBVAP system processes sensitive visual data. Strict adherence to privacy and governance rules is mandatory.

## Authorized-Use Only
This system is intended strictly for authorized border surveillance, critical infrastructure protection, and authorized security operations. Unauthorized surveillance of civilian populations is prohibited.

## Role-Based Access Recommendation
All deployments must implement Role-Based Access Control (RBAC):
- **Operators:** Can view live feeds and acknowledge alerts.
- **Investigators:** Can search historical events and download evidence.
- **Administrators:** Can configure geofences, rules, and system settings.

## Encryption Recommendations
- All data in transit (WebSockets, API) must use TLS 1.2+.
- Evidence storage drives should utilize full-disk encryption (AES-256).

## Retention/Deletion Policy
- Video feeds are NOT recorded indefinitely by default.
- Event evidence (images, metadata) is retained for 30 days unless manually flagged for investigation.
- Unflagged data must be automatically purged via scheduled cron jobs.

## Biometric Data Handling
- **Face Recognition is DISABLED by default.**
- If enabled via explicit authorization, biometric templates must be securely hashed and not stored in raw format.

## Mandatory Human Review
- The AI provides **alerts**, not decisions.
- All high-severity events must be reviewed and confirmed by a human operator before any response action is taken.

## False Positive/Negative Limitations
- AI models have inherent error rates based on weather, lighting, and occlusion.
- Standard operating procedures must account for potential false positives (e.g., wildlife triggering intrusion alerts) and false negatives.

## Audit Logs
- Every configuration change, login, and event acknowledgement is logged immutably in the database to maintain an operational audit trail.

## No Autonomous Enforcement
- The system cannot be connected directly to autonomous weapons or automated enforcement systems without a human-in-the-loop interlock.

## No Legal Certification Claims
- Unless specifically audited by local authorities, outputs from this system serve as operational intelligence and may require traditional verification for legal proceedings.

## Tamper-Evident Evidence Hashes
- All captured evidence frames are immediately hashed (SHA-256). The hash is stored in the database. Any modification to the image file will invalidate the hash, proving tampering.
