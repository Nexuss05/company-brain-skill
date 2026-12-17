---
updated: {{TODAY}}
---
# Security and data handling

> Minimum rules. If a client contract is stricter, the contract wins. Admins only.

- **Secrets:** only in the company secret manager (TBD) or the CI secret store. Rotate on suspicion and when someone leaves.
- **Access:** least privilege, personal accounts, MFA everywhere. Remove access on the last day of a project or employment.
- **Client data:** never copied to personal devices; production data used for testing only anonymised and with consent.
- **AI tools:** no client confidential code or data in AI tools the client has not approved. This brain holds no secrets and no personal data beyond professional cards.
- **Dependencies:** automated vulnerability scanning; critical findings fixed before release.
- **Incidents:** report immediately to TBD; do not try to hide or fix silently. Personal-data breaches have legal deadlines (GDPR: 72 hours to the authority).
- **Devices:** disk encryption, screen lock, OS updates.
