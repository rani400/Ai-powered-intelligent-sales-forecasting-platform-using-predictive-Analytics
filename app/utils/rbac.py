"""Role-Based Access Control (RBAC) policy and FastAPI middleware helper."""
from fastapi import Request
from fastapi.responses import JSONResponse

ROLE_PERMISSIONS: dict[str, dict] = {
    "Admin": {
        "description": "Full platform access including lead deletion, analytics snapshots, and live CRM sync.",
        "can_read": True,
        "can_write_leads": True,
        "can_delete_leads": True,
        "can_run_ai": True,
        "can_crm_dry_run": True,
        "can_crm_live_sync": True,
        "can_manage_analytics": True,
    },
    "Sales Manager": {
        "description": "Manage pipeline, run AI scoring/outreach, move Kanban stages, and generate analytics snapshots.",
        "can_read": True,
        "can_write_leads": True,
        "can_delete_leads": True,
        "can_run_ai": True,
        "can_crm_dry_run": True,
        "can_crm_live_sync": False,
        "can_manage_analytics": True,
    },
    "Sales Rep": {
        "description": "Create/update leads, generate AI insights & outreach drafts, summarize calls, and run CRM dry-runs.",
        "can_read": True,
        "can_write_leads": True,
        "can_delete_leads": False,
        "can_run_ai": True,
        "can_crm_dry_run": True,
        "can_crm_live_sync": False,
        "can_manage_analytics": True,
    },
    "Viewer": {
        "description": "Read-only executive access to Dashboard, Analytics, Leads, and Activity Feeds.",
        "can_read": True,
        "can_write_leads": False,
        "can_delete_leads": False,
        "can_run_ai": False,
        "can_crm_dry_run": False,
        "can_crm_live_sync": False,
        "can_manage_analytics": False,
    },
}


async def rbac_middleware(request: Request, call_next):
    """Enforce role permissions when X-User-Role header is provided.

    Defaults to Admin when omitted so automated integrations without role headers
    remain backward compatible while explicit role contexts are strictly enforced.
    """
    role = request.headers.get("X-User-Role", "Admin").strip() or "Admin"
    if role not in ROLE_PERMISSIONS:
        return JSONResponse(
            status_code=403,
            content={"detail": f"RBAC: Unknown role '{role}'. Allowed roles: {', '.join(ROLE_PERMISSIONS)}"},
        )

    perms = ROLE_PERMISSIONS[role]
    method = request.method.upper()
    path = request.url.path

    if method in ("POST", "PUT", "PATCH", "DELETE"):
        if role == "Viewer":
            return JSONResponse(
                status_code=403,
                content={"detail": f"RBAC: Role 'Viewer' has read-only access and cannot perform {method} {path}."},
            )
        if method == "DELETE" and not perms["can_delete_leads"]:
            return JSONResponse(
                status_code=403,
                content={"detail": f"RBAC: Role '{role}' is not permitted to delete records."},
            )

    return await call_next(request)
