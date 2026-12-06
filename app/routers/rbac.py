"""RBAC introspection endpoints for frontend role switching and security auditing."""
from fastapi import APIRouter, Header
from app.utils.rbac import ROLE_PERMISSIONS

router = APIRouter(prefix='/api/rbac', tags=['System · RBAC'])


@router.get('/roles')
def list_roles(x_user_role: str = Header(default='Admin')):
    """Return RBAC role definitions and active caller permissions."""
    active = x_user_role if x_user_role in ROLE_PERMISSIONS else 'Admin'
    return {
        'current_role': active,
        'permissions': ROLE_PERMISSIONS[active],
        'roles': ROLE_PERMISSIONS,
    }
