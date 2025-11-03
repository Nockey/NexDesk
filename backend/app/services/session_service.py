from datetime import datetime, timedelta
from sqlmodel import Session, select
from app.models.models import User, UserSession
from fastapi import HTTPException
import logging

logger = logging.getLogger(__name__)

class SessionService:
    """Manage user sessions for JWT token tracking and logout"""
    
    @staticmethod
    def create_session(
        session: Session,
        user_id: int,
        token_jti: str,
        refresh_token: str = None,
        ip_address: str = None,
        user_agent: str = None,
        expires_in_hours: int = 24
    ) -> UserSession:
        """Create new user session"""
        
        user_session = UserSession(
            user_id=user_id,
            token_jti=token_jti,
            refresh_token=refresh_token,
            created_at=datetime.utcnow(),
            expires_at=datetime.utcnow() + timedelta(hours=expires_in_hours),
            last_activity=datetime.utcnow(),
            ip_address=ip_address or "unknown",
            user_agent=user_agent,
            revoked=False
        )
        session.add(user_session)
        session.commit()
        session.refresh(user_session)
        logger.info(f"Session created for user {user_id}")
        return user_session
    
    @staticmethod
    def get_session(session: Session, token_jti: str) -> UserSession:
        """Get session by JWT token"""
        return session.exec(
            select(UserSession).where(UserSession.token_jti == token_jti)
        ).first()
    
    @staticmethod
    def is_session_valid(session: Session, token_jti: str) -> bool:
        """Check if session is still valid"""
        user_session = SessionService.get_session(session, token_jti)
        
        if not user_session:
            return False
        
        if user_session.revoked:
            return False
        
        if datetime.utcnow() > user_session.expires_at:
            return False
        
        return True
    
    @staticmethod
    def revoke_session(session: Session, token_jti: str, reason: str = "User logout"):
        """Revoke session (logout)"""
        user_session = SessionService.get_session(session, token_jti)
        if user_session:
            user_session.revoked = True
            user_session.revoked_at = datetime.utcnow()
            user_session.revoke_reason = reason
            session.commit()
            logger.info(f"Session revoked - Reason: {reason}")
    
    @staticmethod
    def revoke_all_user_sessions(session: Session, user_id: int, reason: str = "User revoked all sessions"):
        """Logout from all devices"""
        sessions = session.exec(
            select(UserSession).where(UserSession.user_id == user_id, UserSession.revoked == False)
        ).all()
        
        for user_session in sessions:
            user_session.revoked = True
            user_session.revoked_at = datetime.utcnow()
            user_session.revoke_reason = reason
        
        session.commit()
        logger.info(f"All sessions revoked for user {user_id}")
    
    @staticmethod
    def update_activity(session: Session, token_jti: str):
        """Update last activity time"""
        user_session = SessionService.get_session(session, token_jti)
        if user_session:
            user_session.last_activity = datetime.utcnow()
            session.commit()

session_service = SessionService()
