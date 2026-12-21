# Privacy Compliance Platform

A dependency-free privacy compliance platform written in
pure Python (standard library only). It models privacy workflows including: consent, data subject requests, records of
processing, data classification, retention, privacy impact assessments,
breach incidents, vendor processors, cookie compliance, policy documents,
audit trails, compliance scoring, reporting, persistence, a CLI, and an
API-like in-process router.

It is designed for education, prototyping, internal tooling experiments,
and as a readable reference implementation. It is **not** legal advice and
does not by itself make any organization compliant with any law.

## Features

- **Consent management** — grant, withdraw, expire, purpose checks,
  lawful-basis validation, consent history per data subject.
- **Data subject requests (DSR)** — access, erasure, rectification,
  portability, restriction, objection and opt-out requests with a guarded
  status workflow, jurisdiction deadlines, extensions and overdue tracking.
- **Data inventory / RoPA** — data assets and processing activities,
  search, and a records-of-processing export.
- **Data classification** — field-name based category detection
  (identity, contact, financial, health, location, credentials-like,
  behavioral, technical), sensitivity scoring and record classification.
- **Retention** — retention policies per category, deletion-due
  evaluation, review scheduling.
- **Privacy impact assessments (PIA/DPIA)** — risks with likelihood and
  impact, inherent/residual scoring, approval workflow, high-risk listing.
- **Incident / breach management** — severity, affected-subject counts,
  72-hour notification deadline tracking, containment and closure.
- **Vendor / processor management** — DPA status, country, risk level,
  vendors without a DPA, risk assessment.
- **Cookie compliance** — cookie register by category, consent-required
  logic, banner configuration generation.
- **Policy documents** — versioned privacy policies, publishing,
  subject acknowledgements and acknowledgement rate.
- **Audit log** — append-only, hash-chained audit entries with query,
  export and chain verification.
- **Masking and anonymization** — email/phone/name masking, identifier
  hashing, free-text redaction, record anonymization and pseudonymization.
- **Jurisdictions** — GDPR, UK GDPR, CCPA, CPRA, LGPD and PIPEDA profiles
  with rights lists and DSR deadlines.
- **Compliance engine** — rule-based findings and a 0–100 compliance
  score across consent, DSR, vendors, incidents, policies and retention.
- **Reporting** — dashboard statistics, JSON and Markdown reports.
- **Persistence** — atomic JSON state save/load and platform
  export/import.
- **Interfaces** — a `PrivacyPlatform` facade, an API-like
  `handle_request(method, path, payload)` router, and an argparse CLI.

## Requirements

- Python 3.10 or newer
- No third-party packages

## Quick start

```bash
cd project84-privacy-compliance-platform
python3 -m privacy_compliance demo
python3 -m privacy_compliance dashboard
python3 -m unittest discover -s tests -v
```

## CLI examples

```bash
# Initialize a state file
python3 -m privacy_compliance --state state.json init --organization "Example Org"

# Grant consent and create a data subject request
python3 -m privacy_compliance --state state.json grant-consent \
  --subject subject-1 --purpose marketing --lawful-basis consent
python3 -m privacy_compliance --state state.json create-dsr \
  --subject subject-1 --type access --jurisdiction GDPR

# Register a vendor and an asset
python3 -m privacy_compliance --state state.json add-vendor \
  --name "Analytics Co" --service analytics --country DE --dpa
python3 -m privacy_compliance --state state.json add-asset \
  --name "Customer database" --owner "Data team" --system postgres

# Dashboard and Markdown report
python3 -m privacy_compliance --state state.json dashboard
python3 -m privacy_compliance --state state.json report
```

## Python API example

```python
from privacy_compliance import PrivacyPlatform

platform = PrivacyPlatform(organization_name="Example Org")
consent = platform.grant_consent("subject-1", "marketing", "consent")
print(platform.is_consented("subject-1", "marketing"))  # True

dsr = platform.create_dsr("subject-1", "access", jurisdiction="GDPR")
platform.add_vendor("Analytics Co", "analytics", "DE", dpa_signed=True)
print(platform.dashboard())
print(platform.handle_request("GET", "/health"))
```

See `examples/demo.py` for a fuller runnable scenario.

## Project layout

```text
privacy_compliance/
  __init__.py        package exports and version
  __main__.py        python -m privacy_compliance entry point
  api.py             PrivacyPlatform facade + API-like router
  audit.py           hash-chained audit log
  classification.py  data category and sensitivity classification
  cli.py             argparse command line interface
  compliance.py      findings and compliance scoring engine
  config.py          platform configuration
  consent.py         consent manager
  cookies.py         cookie register and banner config
  dsr.py             data subject request manager
  errors.py          typed exceptions
  incidents.py       breach incident manager
  inventory.py       data assets and processing activities (RoPA)
  jurisdictions.py   GDPR/CCPA/CPRA/LGPD/PIPEDA/UK GDPR profiles
  masking.py         masking, redaction, anonymization
  models.py          shared dataclasses
  persistence.py     atomic JSON persistence
  pia.py             privacy impact assessments
  policies.py        policy documents and acknowledgements
  reporting.py       dashboard stats and report generation
  retention.py       retention policies and deletion evaluation
  utils.py           ids, dates and small helpers
  validation.py      input validation helpers
  vendors.py         vendor / processor register
tests/               unittest suite (50+ tests)
docs/                architecture, API, CLI and frameworks guides
examples/demo.py     end-to-end runnable demo
```

## Testing

```bash
python3 -m unittest discover -s tests -v
```

## Documentation

- [Architecture](docs/architecture.md)
- [API reference](docs/api.md)
- [CLI reference](docs/cli.md)
- [Compliance frameworks](docs/compliance-frameworks.md)

## Design notes

- Every manager validates its inputs and raises typed errors from
  `privacy_compliance.errors` instead of returning sentinel values.
- State is plain JSON-serializable dictionaries, so export/import and
  the CLI state file share exactly one representation.
- The audit log is hash-chained: each entry commits to the previous
  entry hash, and `verify_chain()` detects tampering.
- Deadlines are computed from jurisdiction profiles, never hard-coded
  per call site.

## Author

Ammar — AI Engineer

## License

MIT — see [LICENSE](LICENSE).


---

## 🖼️ Project Snapshot

![Privacy Compliance Platform cover](https://capsule-render.vercel.app/api?type=waving&color=0:0f2027,50:203a43,100:2c5364&height=160&section=header&text=Privacy%20Compliance&fontSize=38&fontColor=ffffff&animation=fadeIn)

![Privacy Compliance Platform repository card](https://github-readme-stats.vercel.app/api/pin/?username=marbdalftah72-spec&repo=privacy-compliance-platform&theme=tokyonight&hide_border=true)

[🌐 Portfolio](https://marbdalftah72-spec.github.io/portfolio/) · [💼 LinkedIn](https://www.linkedin.com/in/ammar-abdelfttah-4279b0325/) · [🐙 GitHub Profile](https://github.com/marbdalftah72-spec)
