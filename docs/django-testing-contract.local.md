---
source: templates://django/django-testing-contract.local.md
version: 2026-12-07+local
---

# django-testing-contract — Project Overrides

> Project-specific additions for `django-testing-contract.md`. This file is never overwritten by `pull.sh`.

## §2.6 CI — deviations from the template

| What | Template (§2.6) | Here |
|---|---|---|
| Trigger | `push: branches: [main]` + `pull_request` (adopted upstream 2026-12-31) | same — a branch push with an open PR fired two runs and mailed twice. A push to a branch with no PR is audited when the PR opens |
| `actions/checkout` | SHA-pinned v5 (adopted upstream 2026-12-31) | `actions/checkout@v5` — v4 is forced onto the deprecated Node 20 runtime |
| Scanner | SHA-pinned v2.7.1 (adopted upstream 2026-12-31) | `osv-scanner-action@v2.7.1` |
| Dependency graph | direct pins only, transitives resolved by the scanner | every installed package pinned, so the audited graph is the shipped graph |

Branch protection stays as the template prescribes (`test-contract-guard` required): `deps-audit` was
red for 30 consecutive runs without blocking a merge, so it is advisory until someone requires it.

`deps-audit` resolves transitive dependencies itself. `idna` (through `requests` → `urllib3`) resolved
to 3.9.0 while pip installs 3.21, so the audit failed on every push from 2026-12-04 to 2026-12-07
(PYSEC-2026-215, patched at 3.15). `requirements.txt` now pins every installed package, direct and
transitive, so the graph the scanner audits is the graph pip installs; a new upstream release cannot
silently change it. Bump a pin explicitly when you upgrade.

Same trap, second time: on 2026-12-12 OSV gained 11 GitHub-reviewed advisories against the pinned
`Django==5.2.18` (fixed in 5.2.20, worst CVE-2026-132092 at CVSS 9.8), so `deps-audit` was red on
every push to `main` from 2026-12-13 until the pin was bumped on 2026-12-31. No code in those
pushes caused it — a pin going stale under a live vulnerability database is the designed failure.

### Upstream — fixed in agent-docs

`agent-docs` (`templates://django/django-testing-contract.md`) now ships the same main-scoped
trigger, SHA-pinned `checkout` v5 and scanner v2.7.1, plus the pin-every-transitive note (updated
2026-12-31; `django-project-setup.md` got the same checkout bump). The table above stays as the
record of what lexa-tarot deviated on first; the vendored copies were synced the same day.
