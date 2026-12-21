# API Reference

## PrivacyPlatform facade

```python
from privacy_compliance import PrivacyPlatform

platform = PrivacyPlatform(
    organization_name="Example Organization",
    default_jurisdiction="GDPR",
)
```

### Consent

- `grant_consent(subject_id, purpose, lawful_basis="consent", version="1.0", source="web") -> dict`
- `withdraw_consent(consent_id) -> dict`
- `is_consented(subject_id, purpose) -> bool`
- Manager extras: `platform.consents.list_for_subject(id)`,
  `purpose_summary()`, `expire_old(max_age_days)`,
  `withdraw_for_subject(subject_id, purpose)`.

### Data subject requests

- `create_dsr(subject_id, request_type, jurisdiction=None) -> dict`
  (due date computed from the jurisdiction deadline)
- Manager extras: `platform.dsrs.transition(id, status)`,
  `extend(id, extra_days=30)`, `assign(id, assignee)`,
  `add_note(id, note)`, `list_overdue()`, `is_overdue(id)`.

### Inventory, vendors, incidents, PIA, cookies, policies, retention

- `add_asset(name, owner, system, categories=None, location="", sensitivity="internal")`
- `add_processing_activity(name, purpose, lawful_basis, categories=None, recipients=None, retention_days=365)`
- `add_vendor(name, service, country, dpa_signed=False, risk_level="medium", categories=None)`
- `report_incident(title, severity="medium", affected_count=0, categories=None)`
- `create_pia(title, activity_id="", owner="", description="")`, then
  `platform.pias.add_risk(pia_id, description, likelihood, impact, mitigation="")`
- `add_cookie(name, domain, category, duration_days=365, provider="")`
- `create_policy(title, version, jurisdiction="GDPR", content="")`,
  `publish_policy(policy_id)`
- `add_retention_policy(category, retention_days, action="delete")`

### Evaluation, reporting, persistence

- `evaluate_compliance() -> {"score", "grade", "findings", "finding_count"}`
- `dashboard() -> dict`
- `markdown_report() -> str`, `json_report() -> str`
- `export_state() -> dict`, `import_state(state)`, `save(path)`,
  `PrivacyPlatform.load(path)`

## API-like router

`handle_request(method, path, payload=None) -> (status_code, body)`

| Method | Path | Description |
| --- | --- | --- |
| GET | `/health` | Liveness and organization |
| GET | `/dashboard` | Dashboard statistics |
| GET | `/jurisdictions` | Jurisdiction profiles |
| GET | `/vendors` | Vendor register |
| GET | `/consents` | Consent records |
| GET | `/dsr` | Data subject requests |
| GET | `/incidents` | Incident register |
| GET | `/report` | Markdown report plus compliance evaluation |
| POST | `/consents` | Grant consent (`subject_id`, `purpose`) |
| POST | `/dsr` | Create a DSR (`subject_id`, `request_type`) |
| POST | `/vendors` | Add a vendor (`name`, `service`, `country`) |
| POST | `/incidents` | Report an incident (`title`, `severity`) |
| POST | `/assets` | Add an asset (`name`, `owner`, `system`) |

Errors return `400` for validation problems (including missing fields)
and `404` for unknown routes or records, always with an `error` message.

## Errors

All errors derive from `privacy_compliance.PrivacyError`:
`ValidationError`, `NotFoundError`, `DuplicateError`,
`StateTransitionError`, and `PermissionDeniedError`.

## Utility modules

- `classification.classify_field(name)`, `classify_record(record)`,
  `record_sensitivity(record)`, `categories_in_record(record)`
- `masking.mask_email`, `mask_phone`, `mask_name`, `redact_text`,
  `anonymize_record`, `pseudonymize`, `hash_identifier`, `generalize_age`
- `jurisdictions.get_jurisdiction`, `list_jurisdictions`, `rights_for`,
  `deadline_days_for_dsr`, `supports_right`
