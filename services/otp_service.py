import random
from datetime import datetime, timedelta
from fastapi import HTTPException
from services.email_service import send_email
from database.models import OTP, User
from .auth import create_access_token
from datetime import timezone

def generate_otp():
    return str(random.randint(100000, 999999))

def generate_and_send_otp(user, db):
    otp_value = generate_otp()
    expiry = datetime.now(timezone.utc) + timedelta(minutes=2)  # 1 minute expiry, timezone-aware

    otp_entry = OTP(email=user.email, otp=otp_value, expires_at=expiry)
    db.add(otp_entry)
    db.commit()

    send_email(user.email, otp_value)


def verify_otp_service(otp: str, db):
    # Get latest OTP record by ID
    otp_record = db.query(OTP).filter(OTP.otp == otp).order_by(OTP.id.desc()).first()

    if not otp_record:
        raise HTTPException(status_code=400, detail="OTP not found")

    # Convert to timezone-aware datetime if needed
    expires_at = otp_record.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    # Compare expiration
    if expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="OTP has expired")

    # Get user
    email = otp_record.email
    user = db.query(User).filter(User.email == email).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Remove used OTP
    db.delete(otp_record)
    db.commit()

    # Create and return JWT token
    token = create_access_token(data={"sub": user.email})
    return token


