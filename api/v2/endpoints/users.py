from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

# Import dependencies
from api.dependencies import get_db, get_current_active_user, check_tenant_access

# Import services
from services.users import UserService

# Import models
from database.models import User

# Import schemas
from schemas.users import UserResponse, UserCreate, UserStatusUpdate

# Initialize router
router = APIRouter(prefix="/users", tags=["users"])

@router.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user: User = Depends(get_current_active_user)):
    """
    Get information about the currently authenticated user
    """
    return current_user

@router.get("/{tenant_id}/users", response_model=List[UserResponse])
async def get_customer_users(
    tenant_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get all users for a specific tenant
    Only accessible to users belonging to the same tenant
    """
    check_tenant_access(current_user, tenant_id)
    service = UserService(db)
    return service.get_users_by_tenant(tenant_id)

@router.post("/{tenant_id}/users", response_model=UserResponse)
async def create_user(
    tenant_id: str,
    user_data: UserCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Create a new user for a tenant
    Only accessible to primary SPOCs or admins of the same tenant
    """
    service = UserService(db)
    return service.create_user(tenant_id, user_data, current_user)

@router.put("/{tenant_id}/users/{user_id}/status", response_model=UserResponse)
async def update_user_status(
    tenant_id: str,
    user_id: str,
    status_update: UserStatusUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Update a user's active status
    Only accessible to primary SPOCs or admins of the same tenant
    """
    check_tenant_access(current_user, tenant_id)
    service = UserService(db)
    return service.update_user_status(user_id, status_update.is_active, current_user)

@router.delete("/{tenant_id}/users/{user_id}")
async def delete_user(
    tenant_id: str,
    user_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Delete a user
    Only accessible to primary SPOCs or admins of the same tenant
    Cannot delete primary SPOC or self
    """
    check_tenant_access(current_user, tenant_id)
    service = UserService(db)
    service.delete_user(tenant_id, user_id, current_user)
    return {"message": "User deleted successfully"}