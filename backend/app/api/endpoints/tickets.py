# backend/app/api/endpoints/tickets.py
import logging
from typing import List
from datetime import datetime
import asyncio # Keep asyncio for gather in create_ticket (if AI call remains async)

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select, SQLModel

from app.api.dependencies import get_session, get_current_user
from app.models.models import (
    User, Ticket, TicketStatus, IssueCategory, Severity, Priority,
    TicketActionLog, AiClassification, UserRole
)
from app.models.schemas import (
    TicketCreate, TicketRead, TicketAssignRequest, TicketStatusUpdateRequest,
    UserRead, IssueCategoryRead, TicketReopenRequest
)
# Import services (ai_service is async, notification and ticket services are now sync)
from app.services import ai_service, notification_service, ticket_service

router = APIRouter()
logger = logging.getLogger(__name__)

# --- create_ticket remains ASYNC (because ai_service is async) ---
@router.post("/", response_model=TicketRead)
async def create_ticket(
    *,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
    ticket_in: TicketCreate,
) -> Ticket:
    """
    Create a new ticket. Calls AI to set initial severity/priority.
    """
    logger.info(f"Attempting to create ticket for user: {current_user.email}")

    # 1. Validate Category (Sync)
    category_statement = select(IssueCategory).where(IssueCategory.category_name == ticket_in.category_name)
    category = session.exec(category_statement).first()
    if not category:
        logger.warning(f"Category '{ticket_in.category_name}' not found.")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Category '{ticket_in.category_name}' not found.")
    logger.info(f"Category found: {category.category_name} (ID: {category.category_id})")

    # 2. Determine Creator (Sync)
    creator_id = current_user.user_id
    creator_user = current_user
    if current_user.role == UserRole.agent and ticket_in.customer_email:
        # ... (find customer logic remains same) ...
        customer_statement = select(User).where(User.email == ticket_in.customer_email).where(User.role == UserRole.customer)
        customer = session.exec(customer_statement).first()
        if not customer:
             logger.warning(f"Agent {current_user.email} tried to create ticket for non-existent customer {ticket_in.customer_email}")
             raise HTTPException(status_code=404, detail=f"Customer with email {ticket_in.customer_email} not found.")
        creator_id = customer.user_id
        creator_user = customer
        logger.info(f"Agent {current_user.email} creating ticket for customer {customer.email} (ID: {creator_id})")
    else:
         logger.info(f"Customer {current_user.email} creating ticket for themselves (ID: {creator_id})")


    # 3. Prepare initial Ticket Data (Defaults before AI)
    # We create the object but don't set severity/priority yet
    ticket = Ticket(
        issue_description=ticket_in.issue_description,
        created_by_id=creator_id,
        category_id=category.category_id,
        status=TicketStatus.new,
        # Set initial low values, AI will override if successful
        severity=Severity.low,
        priority=Priority.low,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )

    ai_log = None
    creation_log = None

    try:
        session.add(ticket)
        session.flush() # Get the ticket_id
        session.refresh(ticket)
        logger.info(f"Ticket object created (ID: {ticket.ticket_id}), pre-AI, pre-commit.")

        # 4. Call REAL AI service (ASYNC) to get suggestions
        ai_suggestion_data = await ai_service.get_ai_classification(session=session, ticket=ticket)
        logger.info(f"AI suggestion received for ticket {ticket.ticket_id}: {ai_suggestion_data}")

        # --- NEW LOGIC: Apply AI suggestions to the ticket object ---
        suggested_severity = ai_suggestion_data.get("suggested_severity")
        suggested_priority = None # We derive priority from severity for now
        # You could add logic based on confidence score: if ai_suggestion_data.get("confidence_score", 0.0) > 0.7:
        if suggested_severity and suggested_severity in [Severity.low, Severity.medium, Severity.high]:
             ticket.severity = suggested_severity
             logger.info(f"Applying AI suggested severity '{suggested_severity}' to ticket {ticket.ticket_id}.")
             # Simple rule: Priority matches Severity unless overridden later
             if suggested_severity == Severity.high:
                 suggested_priority = Priority.high
             elif suggested_severity == Severity.medium:
                 suggested_priority = Priority.medium
             else:
                 suggested_priority = Priority.low
             ticket.priority = suggested_priority
             logger.info(f"Applying derived priority '{suggested_priority}' to ticket {ticket.ticket_id}.")
        else:
             logger.warning(f"AI did not provide a valid severity for ticket {ticket.ticket_id}. Keeping default '{ticket.severity}'.")
        # -----------------------------------------------------------

        # 5. Create AI Log (Sync) - Still log the full suggestion
        ai_log = AiClassification(
            ticket_id=ticket.ticket_id,
            suggested_severity=ai_suggestion_data.get("suggested_severity"), # Log what AI said
            suggested_category_id=ai_suggestion_data.get("suggested_category_id"),
            suggestion_reason=ai_suggestion_data.get("suggestion_reason", "N/A"),
            confidence_score=ai_suggestion_data.get("confidence_score"),
            prompt_used=ai_suggestion_data.get("prompt_used", "N/A"),
        )
        session.add(ai_log)
        logger.info(f"AI Classification log prepared for ticket {ticket.ticket_id}.")

        # 6. Create initial Action Log Entry (Ticket Creation)
        creation_note = f"Ticket created by user ({creator_user.name}). Initial AI Severity: {ticket.severity}, Priority: {ticket.priority}." # Update note
        if current_user.role == UserRole.agent and ticket_in.customer_email:
             creation_note = f"Ticket created by agent ({current_user.name}) for customer ({creator_user.name}). Initial AI Severity: {ticket.severity}, Priority: {ticket.priority}."

        creation_log = TicketActionLog(
            ticket_id=ticket.ticket_id,
            updated_by_id=current_user.user_id, # API user
            action_note=creation_note,
            status_change=TicketStatus.new
        )
        session.add(creation_log)
        logger.info(f"Creation action log prepared for ticket {ticket.ticket_id}.")

        # 7. Commit Transaction (Sync) - This saves the ticket with AI-applied values
        session.add(ticket) # Ensure the updated ticket object is added again before commit
        session.commit()
        session.refresh(ticket)
        if ai_log: session.refresh(ai_log)
        if creation_log: session.refresh(creation_log)
        logger.info(f"Commit successful for ticket {ticket.ticket_id} with Severity={ticket.severity}, Priority={ticket.priority}.")

        # 8. Call MOCK Notification service (SYNC - NO await)
        # ... (Notification logic remains the same) ...
        if creator_user:
            try:
                notification_service.send_notification(
                    to=creator_user.email,
                    message=f"Your ticket #{ticket.ticket_id} ('{ticket.issue_description[:30]}...') has been created successfully.",
                )
            except Exception as notify_exc: logger.error(...)
        else: logger.error(...)
        try:
            notification_service.send_notification(
               to="agent_group@nexdesk.com",
               message=f"New ticket #{ticket.ticket_id} created..."
            )
        except Exception as notify_exc: logger.error(...)


    except HTTPException as http_exc:
         logger.warning(f"HTTPException during ticket creation: {http_exc.detail}")
         session.rollback()
         raise http_exc
    except Exception as e:
        logger.error(f"Error during async ticket creation: {e}", exc_info=True)
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while creating the ticket.",
        )

    return ticket


# --- GET Endpoints remain SYNC ---
@router.get("/my-created", response_model=List[TicketRead])
def read_my_created_tickets(*, session: Session = Depends(get_session), current_user: User = Depends(get_current_user)):
    statement = select(Ticket).where(Ticket.created_by_id == current_user.user_id).order_by(Ticket.updated_at.desc())
    tickets = session.exec(statement).all()
    return tickets

@router.get("/categories", response_model=List[IssueCategoryRead])
def get_categories(*, session: Session = Depends(get_session), current_user: User = Depends(get_current_user)):
    statement = select(IssueCategory).order_by(IssueCategory.category_name)
    categories = session.exec(statement).all()
    return categories

@router.get("/unassigned", response_model=List[TicketRead])
def read_unassigned_tickets(*, session: Session = Depends(get_session), current_user: User = Depends(get_current_user)):
    if current_user.role not in [UserRole.agent, UserRole.manager]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized.")
    statement = select(Ticket).where(
        (Ticket.status == TicketStatus.new) | (Ticket.status == TicketStatus.reopened)
    ).order_by(Ticket.created_at)
    tickets = session.exec(statement).all()
    return tickets

@router.get("/my", response_model=List[TicketRead])
def read_my_assigned_tickets(*, session: Session = Depends(get_session), current_user: User = Depends(get_current_user)):
    if current_user.role != UserRole.engineer:
         raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized.")
    open_statuses = [TicketStatus.assigned, TicketStatus.in_progress, TicketStatus.on_hold]
    statement = select(Ticket).where(Ticket.assigned_to_id == current_user.user_id).where(
        Ticket.status.in_(open_statuses)
    ).order_by(Ticket.priority.desc(), Ticket.created_at)
    tickets = session.exec(statement).all()
    return tickets

@router.get("/engineers", response_model=List[UserRead])
def get_engineers(*, session: Session = Depends(get_session), current_user: User = Depends(get_current_user)):
    if current_user.role not in [UserRole.agent, UserRole.manager]:
         raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized.")
    statement = select(User).where(User.role == UserRole.engineer).order_by(User.name)
    engineers = session.exec(statement).all()
    return engineers


# --- PUT Endpoints become SYNC again (as they only call sync services now) ---

@router.put("/{ticket_id}/assign", response_model=TicketRead)
def assign_ticket_endpoint( # <--- Removed async
    *,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user), # Assigner
    ticket_id: int,
    assign_request: TicketAssignRequest
):
    """Assign a ticket to an engineer (agents/managers). SYNC."""
    if current_user.role not in [UserRole.agent, UserRole.manager]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized.")
    ticket = session.get(Ticket, ticket_id)
    if not ticket: raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    engineer = session.get(User, assign_request.engineer_id)
    if not engineer: raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Engineer user not found")

    try:
        # Call the SYNC service function (NO await)
        updated_ticket = ticket_service.assign_ticket(
            session=session, ticket=ticket, engineer=engineer, assigner=current_user
        )
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logger.error(f"Unexpected error assigning ticket {ticket_id}: {e}", exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Could not assign ticket.")

    return updated_ticket


@router.put("/{ticket_id}/status", response_model=TicketRead)
def update_ticket_status_endpoint( # <--- Removed async
    *,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user), # User making change
    ticket_id: int,
    status_update: TicketStatusUpdateRequest
):
    """Update ticket status (primarily engineers). SYNC."""
    ticket = session.get(Ticket, ticket_id)
    if not ticket: raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")

    try:
        # Call the SYNC service function (NO await)
        updated_ticket = ticket_service.update_ticket_status(
            session=session,
            ticket=ticket,
            user=current_user,
            new_status=status_update.status,
            note=status_update.note
        )
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logger.error(f"Unexpected error updating status for ticket {ticket_id}: {e}", exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Could not update ticket status.")

    return updated_ticket


@router.put("/{ticket_id}/reopen", response_model=TicketRead)
def reopen_ticket_endpoint( # <--- Removed async
    *,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user), # Customer
    ticket_id: int,
    reopen_request: TicketReopenRequest
):
    """Reopen a resolved/closed ticket (customer). SYNC."""
    ticket = session.get(Ticket, ticket_id)
    if not ticket: raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")

    try:
        # Call the SYNC service function (NO await)
        updated_ticket = ticket_service.reopen_ticket(
            session=session,
            ticket=ticket,
            user=current_user,
            note=reopen_request.note
        )
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logger.error(f"Unexpected error reopening ticket {ticket_id}: {e}", exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Could not reopen ticket.")

    return updated_ticket

