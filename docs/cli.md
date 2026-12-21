# CLI Reference

Run the CLI as a module from the project root:

```bash
python3 -m privacy_compliance [--state STATE.json] <command> [options]
```

With `--state`, state is loaded from the JSON file before the command and
saved back afterwards (except `demo`, which always uses seeded data).
Without `--state`, commands run against a fresh in-memory platform.

## Commands

### `init`

Create a new platform state.

```bash
python3 -m privacy_compliance --state state.json init \
  --organization "Example Organization" --jurisdiction GDPR
```

### `demo`

Seed a realistic example organization and print its dashboard.

```bash
python3 -m privacy_compliance demo
```

### `dashboard` and `report`

Print dashboard statistics as JSON, or a Markdown compliance report.

```bash
python3 -m privacy_compliance --state state.json dashboard
python3 -m privacy_compliance --state state.json report
```

### `grant-consent`

```bash
python3 -m privacy_compliance --state state.json grant-consent \
  --subject subject-1 --purpose marketing --lawful-basis consent
```

### `create-dsr`

```bash
python3 -m privacy_compliance --state state.json create-dsr \
  --subject subject-1 --type access --jurisdiction GDPR
```

Request types: `access`, `erasure`, `rectification`, `portability`,
`restriction`, `objection`, `opt_out`, `limit_sensitive`,
`anonymization`, `non_discrimination`.

### `add-vendor`

```bash
python3 -m privacy_compliance --state state.json add-vendor \
  --name "Analytics Co" --service analytics --country DE --dpa
```

### `report-incident`

```bash
python3 -m privacy_compliance --state state.json report-incident \
  --title "Misdirected email" --severity medium --affected 12
```

### `add-asset` and `add-cookie`

```bash
python3 -m privacy_compliance --state state.json add-asset \
  --name "Customer database" --owner "Data team" --system postgres
python3 -m privacy_compliance --state state.json add-cookie \
  --name _analytics --domain example.com --category analytics
```

Cookie categories: `strictly_necessary`, `functional`, `analytics`,
`marketing`, `personalization`.

### `jurisdictions`

List the built-in jurisdiction profiles as JSON.

## Exit codes

- `0` — success
- `1` — a platform error (validation, duplicate, unknown record);
  the message is printed to stderr as `error: ...`
- `2` — argument parsing error (argparse default)
