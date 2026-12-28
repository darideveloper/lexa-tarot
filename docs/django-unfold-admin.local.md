---
source: templates://django/django-unfold-admin.local.md
version: 2026-12-06+local
---

# django-unfold-admin — Project Overrides

> Project-specific additions for `django-unfold-admin.md`. This file is never overwritten by `pull.sh`.

## Project decision: manual sidebar navigation with per-item permission callbacks

This project deviates from the canonical auto-render sidebar (section 3.1 of the vendored guide): `UNFOLD["SIDEBAR"]["navigation"]` in `project/settings.py` is an explicit, hand-ordered list. Auto mode cannot represent what this dashboard needs — named Spanish sections (Operación, Mazo, Cola, Configuración, Acceso) and the Laboratorio custom page, which lives under the `Spread` admin URLs and is not a registered model.

Manual mode is only safe with a `permission` callback on **every** item: Unfold shows an item to all staff when the key is absent. Each item here carries `"permission": _sidebar_model_permission(app_label, model_name)`, defined above `UNFOLD` in `project/settings.py`; it resolves the model's registered `ModelAdmin` and checks `has_view_or_change_permission(request)`, the same gate the changelist enforces. Laboratorio is gated on the `spread` permission. Hiding the link is not access control — the lab view itself is staff-only via `admin_view` and has no model-permission check of its own.

Regression coverage: `SidebarPermissionTests` in `core/tests/test_admin.py` (view-only, change-only, and no-permission staff users). Keep it green when adding sidebar items; a new item without a callback silently re-opens this bug.

Upstream fix: the vendored guide now documents this pattern as section 3.3 in the `agent-docs` template repo. This note stays as the project-specific record; the next `pull.sh` sync brings the upstream text into `docs/django-unfold-admin.md`.

