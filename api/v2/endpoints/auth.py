from fastapi import APIRouter, Depends, HTTPException, status, Body
from fastapi.security import OAuth2PasswordRequestForm
from datetime import timedelta
from sqlalchemy.orm import Session
from api.dependencies import get_db
from services.auth import authenticate_user, create_access_token
from services.otp_service import generate_and_send_otp, verify_otp_service
from schemas.auth import Token
from config import settings
from database.models import User

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)
):
    try:
        print("Debug:", form_data.username)
        user = authenticate_user(form_data.username, form_data.password, db)

        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )

        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={
                "user_id": str(user.id),
                "tenant_id": str(user.tenant_id),
                "email": user.email,
                "role": user.role,
            },
            expires_delta=access_token_expires,
        )

        return {"access_token": access_token, "token_type": "bearer"}

    except Exception as e:
        print("❌ Login error:", str(e))
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/request-otp")
async def request_otp(
    email: str = Body(..., embed=True),
    purpose: str = Body("login", embed=True),  # Add default purpose
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.email == email).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    generate_and_send_otp(user, db)

    if purpose == "reset":
        return {"message": "OTP sent for password reset"}
    return {"message": "OTP sent for login verification"}


@router.post("/verify-otp")
async def verify_otp(
    otp: str = Body(..., embed=True),
    purpose: str = Body("login", embed=True),  # Add default purpose
    db: Session = Depends(get_db),
):
    try:
        token_or_user = verify_otp_service(otp, db)

        if purpose == "reset":
            return {"message": "OTP verified", "email": token_or_user.email}
        return {"access_token": token_or_user, "token_type": "bearer"}

    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
