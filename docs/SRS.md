# Software Requirements Specification — Complete Platform (Milestones 1–4)

## Project
SalesGenie AI — AI-Based Sales Forecasting Platform Using Predictive Analytics

## Implemented Scope (Modules 1–6)
1. **Module 1: Lead Management & Prospect Database** — CRUD lifecycle management, search, filters, duplicate detection, and resilient CSV import.
2. **Module 2: Lead Intelligence & Company Analysis** — Evidence-bounded company snapshots, industry context, information gaps, and transparent qualification scoring.
3. **Module 3: AI Outreach Generation** — Tone-, goal-, and length-controlled email draft generation with OpenAI-compatible LLM integration and local template fallback.
4. **Module 4: Lead Scoring & Recommendation Engine** — Rules-based 0–100 priority scoring, scikit-learn conversion probability estimation, and next-best-action recommendations.
5. **Module 5: Conversation Intelligence & CRM Integration** — Call/meeting transcript summarization, action item & sentiment extraction, Salesforce/HubSpot field mapping, dry-run/live sync, and unified activity feed.
6. **Module 6: Dashboard & Sales Analytics** — Executive KPI metrics, 6-month revenue forecast trajectories, stage conversion funnel, industry win-probability matrix, interactive Kanban pipeline board, automated follow-up queue, `sales_analytics` snapshot persistence, and RBAC enforcement.

## Non-Functional Requirements
- **Performance SLA:** Core AI lead analysis, scoring, outreach generation, and analytics overview endpoints respond within < 5 seconds (verified in automated tests).
- **Security & RBAC:** Role-based access control (`Admin`, `Sales Manager`, `Sales Rep`, `Viewer`) via `X-User-Role` policy enforcement and safe live-CRM admin key gating.
- **Data Integrity:** Versioned Alembic migrations (`0001`, `0002`), SQLite/PostgreSQL foreign-key enforcement, and cascade deletes.
