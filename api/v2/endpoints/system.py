from fastapi import APIRouter, Depends
from datetime import datetime
from api.dependencies import get_current_active_user
from schemas.responses import HealthCheckResponse
from services.policy import PolicyEnforcer
from database.models import User

router = APIRouter(prefix="/system", tags=["system"])

@router.get("/health", response_model=HealthCheckResponse)
async def health_check():
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}

@router.get("/policies")
async def get_user_policies(current_user: User = Depends(get_current_active_user)):
    return {
        "user_id": str(current_user.id),
        "role": current_user.role,
        "tenant_id": str(current_user.tenant_id),
        "permissions": {
            "can_create_users": PolicyEnforcer.can_create_users(current_user),
            "can_update_user_status": PolicyEnforcer.can_update_user_status(current_user),
            "can_view_all_users": PolicyEnforcer.can_view_all_users(current_user),
            "can_delete_users": PolicyEnforcer.can_delete_users(current_user),
        },
        "policies": {
            "user_creation": "Only primary SPOC or admin can create users",
            "user_status_update": "Only primary SPOC or admin can update user status",
            "user_deletion": "Only primary SPOC or admin can delete users (except primary SPOC and self)",
            "primary_spoc": "Cannot create multiple primary SPOCs, cannot deactivate/delete primary SPOC",
            "tenant_isolation": "Users can only manage resources within their own tenant"
        }
    }