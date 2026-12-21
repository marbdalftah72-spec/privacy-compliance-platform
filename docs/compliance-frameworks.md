# Compliance Frameworks

This platform ships simplified operational profiles for six privacy
frameworks. They exist to drive deadlines, rights lists, and reporting
defaults — they are planning aids, not legal advice, and real obligations
depend on facts, sector rules, and current guidance.

| Code | Framework | Region | DSR deadline | Breach notice |
| --- | --- | --- | --- | --- |
| GDPR | General Data Protection Regulation | European Union | 30 days | 72 hours |
| UK_GDPR | UK GDPR | United Kingdom | 30 days | 72 hours |
| CCPA | California Consumer Privacy Act | California, US | 45 days | — |
| CPRA | California Privacy Rights Act | California, US | 45 days | — |
| LGPD | Lei Geral de Protecao de Dados | Brazil | 15 days | — |
| PIPEDA | PIPEDA | Canada | 30 days | — |

## How the platform maps to common obligations

- **Lawful basis and consent** — consent records carry purpose, lawful
  basis, policy version, source, and withdrawal timestamps
  (`consent.py`).
- **Data subject rights** — DSR workflow with identity-verification
  stage, jurisdiction deadlines, one extension, and overdue tracking
  (`dsr.py`).
- **Accountability and records** — data inventory plus processing
  activities export as a records-of-processing document
  (`inventory.py`), and every facade mutation lands in the hash-chained
  audit log (`audit.py`).
- **Data protection by design** — privacy impact assessments with
  likelihood/impact scoring, mitigations, and residual risk (`pia.py`).
- **Breach response** — incident register with severity, affected counts,
  and a 72-hour notification deadline for GDPR-style regimes
  (`incidents.py`).
- **Processor management** — vendor register with DPA status and a
  transfer/sensitivity risk assessment (`vendors.py`).
- **Storage limitation** — retention policies per category with
  deletion-due evaluation (`retention.py`).
- **Transparency** — versioned policy documents with acknowledgements
  (`policies.py`) and a cookie register with banner configuration
  (`cookies.py`).
- **Data minimization helpers** — classification, masking, redaction,
  anonymization, and pseudonymization utilities
  (`classification.py`, `masking.py`).

## Compliance score

The score is an internal health indicator, not a certification. It
deducts points for overdue DSRs, vendors without a DPA, open
high-severity incidents, missing published policies, empty inventory,
missing retention policies, high-risk PIAs, and audit-chain failures.
See `compliance.py` for the exact rules and finding codes.
