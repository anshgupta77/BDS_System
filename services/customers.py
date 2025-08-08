from uuid import UUID
from typing import Dict, Any, Optional
from fastapi import HTTPException, status
from database.models import Customer, User
from schemas.customers import CustomerOnboardingRequest
from services.auth import get_password_hash
import logging

logger = logging.getLogger(__name__)

class CustomerService:
    def __init__(self, db):
        self.db = db
    
    def create_customer_with_primary_spoc(self, onboarding_data: CustomerOnboardingRequest) -> Dict[str, Any]:
        try:
            customer = Customer(
                company_name=onboarding_data.company_name,
                website=onboarding_data.website,
                primary_spoc_name=onboarding_data.primary_spoc_name,
                primary_spoc_title=onboarding_data.primary_spoc_title,
                registered_email=onboarding_data.registered_email,
                phone_number=onboarding_data.phone_number,
                number_of_users=onboarding_data.number_of_users
            )
            
            self.db.add(customer)
            self.db.flush()
            
            primary_spoc = User(
                tenant_id=customer.tenant_id,
                spoc_name=onboarding_data.primary_spoc_name,
                spoc_title=onboarding_data.primary_spoc_title,
                email=onboarding_data.primary_spoc_email,
                phone_number=onboarding_data.primary_spoc_phone,
                is_primary_spoc=True,
                role="primary_spoc",
                hashed_password=get_password_hash(onboarding_data.primary_spoc_password)
            )
            
            self.db.add(primary_spoc)
            self.db.commit()
            
            logger.info(f"Customer {customer.company_name} created with tenant_id: {customer.tenant_id}")
            
            return {
                "customer": customer,
                "primary_spoc": primary_spoc,
                "tenant_id": str(customer.tenant_id)
            }
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error creating customer: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to create customer: {str(e)}"
            )
    
    def get_customer_by_tenant(self, tenant_id: str) -> Optional[Customer]:
        return self.db.query(Customer).filter(Customer.tenant_id == tenant_id).first()