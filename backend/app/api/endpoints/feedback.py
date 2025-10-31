# backend/app/api/endpoints/feedback.py
import logging
from typing import List # Although we only have one endpoint for now

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.api.dependencies import get_session, get_current_user
from app.models.models import User, Ticket, Feedback, TicketStatus
from app.models.schemas import FeedbackCreate, FeedbackRead

router = APIRouter()
logger = logging.getLogger(__name__)

@router.post("/{ticket_id}/feedback", response_model=FeedbackRead, status_code=status.HTTP_201_CREATED)
def submit_feedback(
    *,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user), # The customer giving feedback
    ticket_id: int,
    feedback_in: FeedbackCreate
):
    """
    Allows the customer who created a ticket to submit feedback (rating/comment).
    Protected: Requires logged-in user.
    Validation:
        - Checks if the ticket exists.
        - Checks if the current user is the ticket creator.
        - Checks if the ticket status is 'resolved' or 'closed'.
        - Checks if feedback already exists for this ticket.
    """
    logger.info(f"Attempting to submit feedback for ticket {ticket_id} by user {current_user.email}")

    # 1. Get the ticket
    ticket = session.get(Ticket, ticket_id)
    if not ticket:
        logger.warning(f"Feedback submission failed: Ticket {ticket_id} not found.")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")

    # 2. Validate ownership
    if ticket.created_by_id != current_user.user_id:
        logger.warning(f"Feedback submission failed: User {current_user.email} not creator of ticket {ticket_id}.")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only submit feedback for your own tickets.",
        )

    # 3. Validate ticket status (Allow feedback only after resolution)
    if ticket.status not in [TicketStatus.resolved, TicketStatus.closed]:
        logger.warning(f"Feedback submission failed: Ticket {ticket_id} status is {ticket.status}.")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Feedback can only be submitted for resolved or closed tickets (current status: {ticket.status}).",
        )

    # 4. Check if feedback already exists
    existing_feedback_statement = select(Feedback).where(Feedback.ticket_id == ticket_id)
    existing_feedback = session.exec(existing_feedback_statement).first()
    if existing_feedback:
        logger.warning(f"Feedback submission failed: Feedback already exists for ticket {ticket_id}.")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, # 409 Conflict
            detail="Feedback has already been submitted for this ticket.",
        )

    # 5. Create Feedback object
    feedback = Feedback(
        ticket_id=ticket_id,
        rating=feedback_in.rating,
        comment=feedback_in.comment
        # feedback_time is handled by default_factory in the model
    )

    # 6. Add, Commit, Refresh
    try:
        session.add(feedback)
        session.commit()
        session.refresh(feedback)
        logger.info(f"Feedback submitted successfully for ticket {ticket_id} by {current_user.email}")
    except Exception as e:
        logger.error(f"Error committing feedback for ticket {ticket_id}: {e}", exc_info=True)
        session.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Database error submitting feedback.")

    return feedback
