from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from datetime import datetime

# Import dependencies
from api.dependencies import get_db, get_current_active_user, check_tenant_access

# Import services
from services.customers import CustomerService
from services.pinecone import PineconeService

# Import models
from database.models import Customer, User

# Import schemas
from schemas.customers import CustomerResponse, CustomerOnboardingRequest
from schemas.responses import PineconeIndexResponse

# Initialize router
router = APIRouter(prefix="/customers", tags=["customers"])

@router.post("/onboard", response_model=Dict[str, Any])
async def onboard_customer(
    onboarding_data: CustomerOnboardingRequest,
    db: Session = Depends(get_db)
):
    """
    Onboard a new customer with their primary SPOC user.
    Creates both the customer record and the primary SPOC user account.
    Also initializes a Pinecone index for the customer's tenant.
    """
    service = CustomerService(db)
    pinecone_service = PineconeService()
    
    # Check if customer email already exists
    existing_customer = db.query(Customer).filter(
        Customer.registered_email == onboarding_data.registered_email
    ).first()
    
    if existing_customer:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Customer with this email already exists"
        )
    
    # Check if primary SPOC email already exists
    existing_user = db.query(User).filter(User.email == onboarding_data.primary_spoc_email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with primary SPOC email already exists"
        )
    
    # Create customer and primary SPOC
    result = service.create_customer_with_primary_spoc(onboarding_data)
    
    # Initialize Pinecone index for the tenant
    pinecone_result = pinecone_service.create_tenant_index(result["tenant_id"])
    
    return {
        "message": "Customer onboarded successfully",
        "customer_id": str(result["customer"].id),
        "tenant_id": result["tenant_id"],
        "primary_spoc_id": str(result["primary_spoc"].id),
        "primary_spoc_email": result["primary_spoc"].email,
        "pinecone_index": pinecone_result["index_name"]
    }

@router.get("/{tenant_id}", response_model=CustomerResponse)
async def get_customer(
    tenant_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get customer details by tenant ID.
    Only accessible to users belonging to the same tenant.
    """
    # Verify the requesting user has access to this tenant
    check_tenant_access(current_user, tenant_id)
    
    service = CustomerService(db)
    customer = service.get_customer_by_tenant(tenant_id)
    
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found"
        )
    
    return customer

@router.get("/{tenant_id}/pinecone-index", response_model=PineconeIndexResponse)
async def get_pinecone_index_info(
    tenant_id: str,
    current_user: User = Depends(get_current_active_user)
):
    """
    Get information about the Pinecone index for a specific tenant.
    Only accessible to users belonging to the same tenant.
    """
    # Verify the requesting user has access to this tenant
    check_tenant_access(current_user, tenant_id)
    
    pinecone_service = PineconeService()
    index_name = pinecone_service.get_index_name(tenant_id)
    
    return {
        "tenant_id": tenant_id,
        "index_name": index_name,
        "status": "active"
    }