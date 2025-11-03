from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlmodel import Session

from app.api.dependencies import get_session, get_current_user
from app.models.models import User
from app.services.comment_service import comment_service
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

class CommentCreate(BaseModel):
    content: str
    is_internal: bool = False

class CommentUpdate(BaseModel):
    content: str

class CommentRead(BaseModel):
    comment_id: int
    ticket_id: int
    user_id: int
    content: str
    is_internal: bool
    created_at: str
    class Config:
        from_attributes = True

@router.post("/{ticket_id}/comments", response_model=CommentRead, status_code=status.HTTP_201_CREATED)
def create_comment(
    *,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
    ticket_id: int,
    comment_in: CommentCreate
):
    """Create a comment on a ticket"""
    logger.info(f"Creating comment on ticket {ticket_id} by user {current_user.email}")
    
    try:
        comment = comment_service.create_comment(
            session=session,
            ticket_id=ticket_id,
            user_id=current_user.user_id,
            content=comment_in.content,
            is_internal=comment_in.is_internal
        )
        return comment
    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"Error creating comment: {e}", exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Could not create comment")

@router.get("/{ticket_id}/comments", response_model=List[CommentRead])
def get_comments(
    *,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
    ticket_id: int
):
    """Get all comments for a ticket"""
    logger.info(f"Fetching comments for ticket {ticket_id}")
    
    try:
        comments = comment_service.get_ticket_comments(session=session, ticket_id=ticket_id)
        return comments
    except Exception as e:
        logger.error(f"Error fetching comments: {e}", exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Could not fetch comments")

@router.put("/comments/{comment_id}", response_model=CommentRead)
def update_comment(
    *,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
    comment_id: int,
    comment_in: CommentUpdate
):
    """Update a comment"""
    logger.info(f"Updating comment {comment_id} by user {current_user.email}")
    
    try:
        comment = comment_service.update_comment(
            session=session,
            comment_id=comment_id,
            user_id=current_user.user_id,
            content=comment_in.content
        )
        return comment
    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"Error updating comment: {e}", exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Could not update comment")

@router.delete("/comments/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_comment(
    *,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
    comment_id: int
):
    """Delete a comment"""
    logger.info(f"Deleting comment {comment_id} by user {current_user.email}")
    
    try:
        comment_service.delete_comment(
            session=session,
            comment_id=comment_id,
            user_id=current_user.user_id
        )
        return None
    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"Error deleting comment: {e}", exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Could not delete comment")
