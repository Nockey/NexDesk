from datetime import datetime, timedelta
from sqlmodel import Session, select
from app.models.models import User, LoginAttempt
from fastapi import HTTPException
import logging

logger = logging.getLogger(__name__)

class SecurityService:
    """Handle rate limiting, account lockout, and security tracking"""
    
    MAX_FAILED_ATTEMPTS = 5
    LOCKOUT_DURATION_MINUTES = 15
    RATE_LIMIT_WINDOW_MINUTES = 15
    
    @staticmethod
    def track_login_attempt(session: Session, email: str, ip_address: str, success: bool, failure_reason: str = None):
        """Track login attempt for rate limiting"""
        attempt = LoginAttempt(
            email=email,
            ip_address=ip_address,
            success=success,
            failure_reason=failure_reason,
            attempted_at=datetime.utcnow()
        )
        session.add(attempt)
        session.commit()
        logger.info(f"Login attempt tracked - Email: {email}, Success: {success}, IP: {ip_address}")
    
    @staticmethod
    def check_rate_limit(session: Session, email: str, ip_address: str) -> bool:
        """Check if email/IP has exceeded rate limit"""
        cutoff = datetime.utcnow() - timedelta(minutes=SecurityService.RATE_LIMIT_WINDOW_MINUTES)
        
        failed_attempts = session.exec(
            select(LoginAttempt).where(
                LoginAttempt.email == email,
                LoginAttempt.ip_address == ip_address,
                LoginAttempt.success == False,
                LoginAttempt.attempted_at > cutoff
            )
        ).all()
        
        is_rate_limited = len(failed_attempts) >= SecurityService.MAX_FAILED_ATTEMPTS
        if is_rate_limited:
            logger.warning(f"Rate limit exceeded for {email} from {ip_address}")
        return is_rate_limited
    
    @staticmethod
    def should_lock_account(session: Session, user_id: int) -> bool:
        """Check if account should be locked"""
        user = session.get(User, user_id)
        if not user:
            return False
        
        if user.account_locked and user.locked_until:
            if datetime.utcnow() > user.locked_until:
                user.account_locked = False
                user.failed_login_attempts = 0
                session.commit()
                logger.info(f"Account {user.email} unlocked - lockout period expired")
                return False
            return True
        
        return False
    
    @staticmethod
    def lock_account(session: Session, user_id: int):
        """Lock account due to multiple failed attempts"""
        user = session.get(User, user_id)
        if user:
            user.account_locked = True
            user.locked_until = datetime.utcnow() + timedelta(minutes=SecurityService.LOCKOUT_DURATION_MINUTES)
            session.commit()
            logger.warning(f"Account locked: {user.email} until {user.locked_until}")
    
    @staticmethod
    def reset_failed_attempts(session: Session, user_id: int):
        """Reset failed login attempts after successful login"""
        user = session.get(User, user_id)
        if user:
            user.failed_login_attempts = 0
            user.last_failed_login = None
            user.last_login_at = datetime.utcnow()
            session.commit()
            logger.info(f"Failed login attempts reset for {user.email}")
    
    @staticmethod
    def increment_failed_attempts(session: Session, user_id: int):
        """Increment failed login attempts"""
        user = session.get(User, user_id)
        if user:
            user.failed_login_attempts += 1
            user.last_failed_login = datetime.utcnow()
            
            if user.failed_login_attempts >= SecurityService.MAX_FAILED_ATTEMPTS:
                SecurityService.lock_account(session, user_id)
                logger.warning(f"Account locked due to failed attempts: {user.email}")
            else:
                session.commit()

security_service = SecurityService()
