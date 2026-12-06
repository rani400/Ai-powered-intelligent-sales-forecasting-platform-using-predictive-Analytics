# API Contracts — SalesGenie AI (Modules 1–6 & RBAC)

Base URL: `http://127.0.0.1:8000` (Swagger UI available at `/docs`)

## System & RBAC
- `GET /health` — Application status, version (`2.0.0`), active module count (`6`), and enabled integrations.
- `GET /api/rbac/roles` — Returns RBAC role definitions (`Admin`, `Sales Manager`, `Sales Rep`, `Viewer`) and active caller permissions based on `X-User-Role` header.

## Module 1 — Lead Management (`/api/leads`)
- `GET /api/leads` — Paginated lead list with `search`, `lead_status`, `industry`, `active_only`, `page`, `page_size`.
- `POST /api/leads` — Create a prospect (`201 Created`), enforces duplicate email/company+contact rules.
- `POST /api/leads/import` — Bulk CSV import with `duplicate_policy` (`reject`, `skip`, `update_existing`).
- `GET /api/leads/{lead_id}` — Retrieve single lead.
- `PATCH /api/leads/{lead_id}` — Partial update.
- `DELETE /api/leads/{lead_id}` — Delete lead and cascade child records (`204 No Content`).

## Module 2 — Lead Intelligence (`/api/intelligence`)
- `POST /api/intelligence/{lead_id}/analyze` — Generate and store structured company summary, context, opportunities, gaps, and rule-based qualification score.
- `GET /api/intelligence/{lead_id}` — Retrieve latest saved analysis.

## Module 3 — AI Outreach (`/api/outreach`)
- `POST /api/outreach/generate` — Generate and store reviewable email draft (`tone`, `communication_goal`, `email_length`).
- `GET /api/outreach/leads/{lead_id}/drafts` — Retrieve saved draft history for a lead.

## Module 4 — Lead Scoring (`/api/scoring`)
- `POST /api/scoring/{lead_id}/score` — Calculate 0–100 priority score, ML/heuristic conversion probability, and next-best-action recommendation.
- `GET /api/scoring/{lead_id}` — Retrieve latest saved score.
- `GET /api/scoring/model/status` — Retrieve trained ML model availability, metrics, and limitations notice.

## Module 5 — Conversation Intelligence & CRM (`/api/conversations`, `/api/crm`)
- `GET /api/conversations/samples` — Pre-loaded sample sales call transcripts.
- `POST /api/conversations/summarize` — Extract executive summary, key discussion points, action items, and sentiment; persist in `sales_interactions`.
- `GET /api/conversations/lead/{lead_id}` — List interactions for a lead.
- `GET /api/conversations/recent` — Chronological cross-module activity feed.
- `GET /api/crm/mappings/{provider}` — Salesforce/HubSpot field mapping specification.
- `GET /api/crm/preview/{provider}/{lead_id}` — Preview outbound CRM payload.
- `POST /api/crm/sync/{provider}/{lead_id}` — Dry-run validation or gated live CRM sync (`crm_sync_logs`).
- `GET /api/crm/logs` — Retrieve CRM synchronization audit history.

## Module 6 — Sales Analytics & Forecasting (`/api/analytics`)
- `GET /api/analytics/overview` — Live KPIs (pipeline value, weighted pipeline, conversion rate, avg response time, avg sales cycle), stage funnel, industry matrix, score distribution, Kanban cards, follow-up recommendations, and 6-month forecast trajectory.
- `POST /api/analytics/snapshot` — Persist a point-in-time analytics snapshot in `sales_analytics`.
- `GET /api/analytics/snapshots` — Retrieve historical analytics snapshots.
- `PATCH /api/analytics/pipeline/{lead_id}/stage` — Move lead Kanban stage and optionally recompute score.
- `POST /api/analytics/seed-demo` — Seed realistic 10-prospect pipeline across all 6 modules.
