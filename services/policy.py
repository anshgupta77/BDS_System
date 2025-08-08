from database.models import UserRole

class PolicyEnforcer:
    """Centralized policy enforcement for user actions"""
    
    @staticmethod
    def can_create_users(user) -> bool:
        return user.role in [UserRole.PRIMARY_SPOC, UserRole.ADMIN]
    
    @staticmethod
    def can_update_user_status(user) -> bool:
        return user.role in [UserRole.PRIMARY_SPOC, UserRole.ADMIN]
    
    @staticmethod
    def can_view_all_users(user) -> bool:
        return True
    
    @staticmethod
    def can_delete_users(user) -> bool:
        return user.role in [UserRole.PRIMARY_SPOC, UserRole.ADMIN]