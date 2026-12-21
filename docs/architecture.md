# Architecture

## Overview

The platform is a layered, dependency-free Python package. Each privacy
subsystem is an independent manager with validated inputs, typed errors,
and JSON-serializable state. A single facade (`PrivacyPlatform`) wires the
managers together, writes audit entries for mutating operations, and
exposes reporting, persistence, and an API-like router.

```text
CLI (cli.py) ──────────────┐
API-like router (api.py) ──┼──> PrivacyPlatform facade
Python callers ────────────┘        │
                                    ├── ConsentManager
                                    ├── DSRManager
                                    ├── InventoryManager (assets + RoPA)
                                    ├── RetentionManager
                                    ├── PIAManager
                                    ├── IncidentManager
                                    ├── VendorManager
                                    ├── CookieManager
                                    ├── PolicyManager
                                    ├── AuditLog (hash-chained)
                                    ├── ComplianceEngine
                                    └── ReportGenerator
```

## Layers

1. **Foundations** — `errors`, `utils`, `validation`, `models`,
   `config`, `jurisdictions`, `classification`, `masking`. No manager
   depends on another manager at this layer.
2. **Managers** — one class per subsystem. Each manager owns its records,
   enforces its workflow transitions, and implements
   `export_state()` / `import_state()` with plain dictionaries.
3. **Facade** — `api.PrivacyPlatform` composes the managers, audits
   mutations, computes compliance evaluation inputs, and provides
   `handle_request(method, path, payload)` routing.
4. **Interfaces** — `cli.py` (argparse) and the router share the facade,
   so behavior cannot drift between entry points.

## State and persistence

State is a versioned JSON document (`state_version: 1`) containing the
config and every manager's exported records. `persistence.JsonStore`
writes atomically: serialize to a temporary file in the target directory,
then rename over the destination, so a crash cannot leave a half-written
state file.

## Audit chain

Every audit entry stores the SHA-256 hash of its own canonical JSON plus
the previous entry's hash. `AuditLog.verify_chain()` recomputes the chain
and detects edits, deletions, or reordering.

## Workflows

- DSR: `received → verifying → in_progress → fulfilled/rejected`, with a
  one-time extension from `in_progress`.
- Incident: `reported → investigating → contained → notified → closed`.
- PIA: `draft → in_review → approved/rejected`; approval requires at
  least one assessed risk and a named approver.
- Policy: `draft → published → archived`; publishing archives the
  previously published policy with the same title.

Illegal transitions raise `StateTransitionError` everywhere.

## Compliance scoring

`ComplianceEngine.evaluate` applies rule-based deductions (critical 20,
high 10, medium 5, low 2) to a base score of 100 and returns findings
with stable codes such as `DSR_OVERDUE` and `VENDOR_NO_DPA`, so reports
and dashboards can group or filter them.

## Extending

Add a manager module, give it `export_state`/`import_state`, wire it into
`PrivacyPlatform`, add its slice to the state document (bumping
`STATE_VERSION` if the shape changes incompatibly), and add tests. Keep
validation inside the manager so every interface inherits it.
