from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlmodel import Session, select
from pydantic import BaseModel

from app.api.dependencies import get_session, get_current_user, oauth2_scheme
from app.models.models import User
from app.services.session_service import session_service
from app.services.security_service import security_service
from app.core import security
import logging
import uuid

logger = logging.getLogger(__name__)

router = APIRouter()

class LogoutRequest(BaseModel):
    logout_all_devices: bool = False

class VerifyEmailRequest(BaseModel):
    token: str

@router.post("/logout")
def logout(
    *,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
    token: str = Depends(oauth2_scheme),
    logout_request: LogoutRequest = None
):
    """Logout user - revoke current session or all sessions"""
    logger.info(f"Logout requested by {current_user.email}")
    
    try:
        # Extract JTI from token (unique token ID)
        from jose import jwt
        payload = jwt.decode(token, security.settings.SECRET_KEY, algorithms=[security.settings.ALGORITHM])
        token_jti = payload.get("jti") or token[:16]  # Fallback to token prefix if no jti
        
        if logout_request and logout_request.logout_all_devices:
            session_service.revoke_all_user_sessions(session, current_user.user_id, reason="User logout all devices")
            logger.info(f"All sessions revoked for {current_user.email}")
            return {"message": "Logged out from all devices"}
        else:
            session_service.revoke_session(session, token_jti, reason="User logout")
            logger.info(f"Session revoked for {current_user.email}")
            return {"message": "Logged out successfully"}
    
    except Exception as e:
        logger.error(f"Logout error: {e}", exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Logout failed")

@router.post("/verify-email")
def verify_email(
    *,
    session: Session = Depends(get_session),
    verify_request: VerifyEmailRequest
):
    """Verify email with token"""
    logger.info(f"Email verification attempted with token: {verify_request.token[:10]}...")
    
    try:
        # Find user with this verification token
        statement = select(User).where(User.verification_token == verify_request.token)
        user = session.exec(statement).first()
        
        if not user:
            logger.warning("Verification failed: Token not found")
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid verification token")
        
        if user.email_verified:
            logger.info(f"Email already verified for {user.email}")
            return {"message": "Email is already verified"}
        
        # Check if token expired
        if user.verification_token_expires and datetime.utcnow() > user.verification_token_expires:
            logger.warning(f"Verification token expired for {user.email}")
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Verification token has expired")
        
        # Mark email as verified
        user.email_verified = True
        user.verification_token = None
        user.verification_token_expires = None
        session.commit()
        
        logger.info(f"Email verified successfully for {user.email}")
        return {"message": "Email verified successfully. You can now login."}
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Email verification error: {e}", exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Verification failed")

@router.post("/request-verification-email")
def request_verification_email(
    *,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Request a new verification email (for testing)"""
    logger.info(f"Verification email requested by {current_user.email}")
    
    try:
        if current_user.email_verified:
            return {"message": "Email is already verified"}
        
        # Generate new verification token
        current_user.verification_token = str(uuid.uuid4())
        current_user.verification_token_expires = datetime.utcnow() + timedelta(hours=24)
        session.commit()
        
        logger.info(f"New verification token generated for {current_user.email}")
        
        # In production: Send email here
        # For now: Return token for testing (check database directly)
        return {
            "message": "Verification email would be sent",
            "token_for_testing": current_user.verification_token,
            "expires_in_hours": 24
        }
    
    except Exception as e:
        logger.error(f"Error requesting verification email: {e}", exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Could not request verification")
