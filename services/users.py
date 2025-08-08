from uuid import UUID
from typing import List, Optional
from datetime import datetime
from fastapi import HTTPException, status
from database.models import User, Customer
from schemas.users import UserCreate
from services.auth import get_password_hash
from services.policy import PolicyEnforcer
import logging

logger = logging.getLogger(__name__)

class UserService:
    def __init__(self, db):
        self.db = db
    
    def create_user(self, tenant_id: str, user_data: UserCreate, requesting_user: User) -> User:
        if not PolicyEnforcer.can_create_users(requesting_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only primary SPOC or admin can create users"
            )
        
        if str(requesting_user.tenant_id) != tenant_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot create users for different tenant"
            )
        
        existing_user = self.db.query(User).filter(User.email == user_data.email).first()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User with this email already exists"
            )
        
        if user_data.is_primary_spoc:
            existing_primary_spoc = self.db.query(User).filter(
                User.tenant_id == tenant_id,
                User.is_primary_spoc == True
            ).first()
            
            if existing_primary_spoc:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="A primary SPOC already exists for this tenant"
                )
        
        customer = self.db.query(Customer).filter(Customer.tenant_id == tenant_id).first()
        if customer:
            current_user_count = self.db.query(User).filter(User.tenant_id == tenant_id).count()
            if current_user_count >= customer.number_of_users:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"User limit reached. Maximum {customer.number_of_users} users allowed."
                )
        
        new_user = User(
            tenant_id=tenant_id,
            spoc_name=user_data.spoc_name,
            spoc_title=user_data.spoc_title,
            email=user_data.email,
            phone_number=user_data.phone_number,
            is_primary_spoc=user_data.is_primary_spoc,
            role="primary_spoc" if user_data.is_primary_spoc else "user",
            hashed_password=get_password_hash(user_data.password)
        )
        
        try:
            self.db.add(new_user)
            self.db.commit()
            self.db.refresh(new_user)
            logger.info(f"User {new_user.email} created for tenant {tenant_id}")
            return new_user
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error creating user: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to create user: {str(e)}"
            )
    
    def update_user_status(self, user_id: str, is_active: bool, requesting_user: User) -> User:
        if not PolicyEnforcer.can_update_user_status(requesting_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only primary SPOC or admin can update user status"
            )
        
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        if requesting_user.tenant_id != user.tenant_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot update users from different tenant"
            )
        
        if user.is_primary_spoc and not is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot deactivate primary SPOC"
            )
        
        user.is_active = is_active
        user.updated_at = datetime.utcnow()
        
        try:
            self.db.commit()
            self.db.refresh(user)
            logger.info(f"User {user.email} status updated to {'active' if is_active else 'inactive'}")
            return user
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error updating user status: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to update user status: {str(e)}"
            )
    
    def get_users_by_tenant(self, tenant_id: str) -> List[User]:
        return self.db.query(User).filter(User.tenant_id == tenant_id).all()
    
    def delete_user(self, tenant_id: str, user_id: str, requesting_user: User) -> None:
        if not PolicyEnforcer.can_delete_users(requesting_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only primary SPOC or admin can delete users"
            )
        
        user = self.db.query(User).filter(User.id == user_id, User.tenant_id == tenant_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        if user.is_primary_spoc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete primary SPOC"
            )
        
        if str(user.id) == str(requesting_user.id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete your own account"
            )
        
        self.db.delete(user)
        self.db.commit()
        logger.info(f"User {user.email} deleted by {requesting_user.email}")