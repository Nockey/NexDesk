from datetime import datetime
from sqlmodel import Session, select
from app.models.models import TicketComment, Ticket, User
from fastapi import HTTPException
import logging

logger = logging.getLogger(__name__)

class CommentService:
    """Manage ticket comments"""
    
    @staticmethod
    def create_comment(
        session: Session,
        ticket_id: int,
        user_id: int,
        content: str,
        is_internal: bool = False
    ) -> TicketComment:
        """Create new comment on ticket"""
        
        ticket = session.get(Ticket, ticket_id)
        if not ticket:
            raise HTTPException(status_code=404, detail="Ticket not found")
        
        user = session.get(User, user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        comment = TicketComment(
            ticket_id=ticket_id,
            user_id=user_id,
            content=content,
            content_type="text",
            is_internal=is_internal,
            created_at=datetime.utcnow()
        )
        
        session.add(comment)
        ticket.updated_at = datetime.utcnow()
        session.commit()
        session.refresh(comment)
        logger.info(f"Comment created for ticket {ticket_id} by user {user_id}")
        
        return comment
    
    @staticmethod
    def get_ticket_comments(session: Session, ticket_id: int) -> list:
        """Get all comments for ticket"""
        
        comments = session.exec(
            select(TicketComment).where(
                TicketComment.ticket_id == ticket_id,
                TicketComment.is_deleted == False
            ).order_by(TicketComment.created_at.asc())
        ).all()
        
        return comments
    
    @staticmethod
    def update_comment(session: Session, comment_id: int, user_id: int, content: str) -> TicketComment:
        """Update comment (only by author)"""
        
        comment = session.get(TicketComment, comment_id)
        if not comment:
            raise HTTPException(status_code=404, detail="Comment not found")
        
        if comment.user_id != user_id:
            raise HTTPException(status_code=403, detail="Not authorized to edit this comment")
        
        comment.content = content
        comment.updated_at = datetime.utcnow()
        comment.edited = True
        session.commit()
        session.refresh(comment)
        logger.info(f"Comment {comment_id} updated by user {user_id}")
        
        return comment
    
    @staticmethod
    def delete_comment(session: Session, comment_id: int, user_id: int) -> bool:
        """Soft delete comment"""
        
        comment = session.get(TicketComment, comment_id)
        if not comment:
            raise HTTPException(status_code=404, detail="Comment not found")
        
        if comment.user_id != user_id:
            raise HTTPException(status_code=403, detail="Not authorized to delete this comment")
        
        comment.is_deleted = True
        comment.deleted_at = datetime.utcnow()
        session.commit()
        logger.info(f"Comment {comment_id} deleted by user {user_id}")
        
        return True

comment_service = CommentService()
