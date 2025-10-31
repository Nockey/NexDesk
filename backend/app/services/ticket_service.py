# backend/app/services/ticket_service.py
from datetime import datetime
from sqlmodel import Session, select
from fastapi import HTTPException, status

from app.models.models import (
    Ticket, User, TicketStatus, TicketActionLog, UserRole
)
# Import MOCK notification service
from app.services import notification_service # This is the sync mock version
import logging

logger = logging.getLogger(__name__)

# --- assign_ticket is SYNC ---
def assign_ticket( # <--- Removed async
    session: Session, ticket: Ticket, engineer: User, assigner: User
) -> Ticket:
    """Assigns a ticket to an engineer. SYNC."""
    logger.info(f"Attempting to assign ticket {ticket.ticket_id} to {engineer.email} by {assigner.email}")
    # --- Validation ---
    if ticket.status not in [TicketStatus.new, TicketStatus.reopened]:
        logger.warning(f"Assign failed: Ticket {ticket.ticket_id} has invalid status {ticket.status}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Ticket #{ticket.ticket_id} cannot be assigned (status: {ticket.status}).",
        )
    if engineer.role != UserRole.engineer:
         logger.warning(f"Assign failed: User {engineer.email} is not an engineer.")
         raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"User {engineer.email} is not an engineer.",
        )

    # --- Update ticket fields (Sync) ---
    ticket.assigned_to_id = engineer.user_id
    ticket.status = TicketStatus.assigned
    ticket.updated_at = datetime.utcnow()

    # --- Create action log (Sync) ---
    log_entry = TicketActionLog(
        ticket_id=ticket.ticket_id,
        updated_by_id=assigner.user_id, # Log the user performing the action
        action_note=f"Assigned to engineer {engineer.name} ({engineer.email}) by {assigner.name}.",
        status_change=TicketStatus.assigned,
    )
    session.add(log_entry)
    session.add(ticket) # Add the updated ticket object to the session

    # --- Commit changes (Sync) ---
    try:
        session.commit()
        session.refresh(ticket) # Refresh to get DB-generated fields/confirm state
        session.refresh(log_entry) # Refresh log entry too if needed later
        logger.info(f"Ticket {ticket.ticket_id} assigned successfully to {engineer.email}")
    except Exception as e:
         logger.error(f"Error committing assignment for ticket {ticket.ticket_id}: {e}", exc_info=True)
         session.rollback() # Rollback transaction on error
         raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Database error during assignment.")


    # --- Call MOCK notification (Sync - NO await) ---
    try:
        notification_service.send_notification(
            to=engineer.email,
            message=f"New ticket #{ticket.ticket_id} has been assigned to you. Issue: '{ticket.issue_description[:50]}...'",
        )
    except Exception as notify_exc:
         # Log notification errors but don't fail the whole operation
         logger.error(f"Failed to send mock assignment notification for ticket {ticket.ticket_id}: {notify_exc}", exc_info=True)

    return ticket

# --- update_ticket_status is SYNC ---
def update_ticket_status( # <--- Removed async
    session: Session, ticket: Ticket, user: User, new_status: TicketStatus, note: str
) -> Ticket:
    """Updates the status of a ticket. SYNC."""
    logger.info(f"Attempting status update for ticket {ticket.ticket_id} to {new_status} by {user.email}")

    # --- Validation & State Transition Logic ---
    valid_engineer_statuses = [TicketStatus.in_progress, TicketStatus.resolved, TicketStatus.on_hold]
    current_status = ticket.status

    if new_status == current_status:
         logger.info(f"Status update skipped: Ticket {ticket.ticket_id} is already '{new_status}'.")
         return ticket # No change needed

    # Engineer-specific actions
    if new_status in valid_engineer_statuses:
        if ticket.assigned_to_id != user.user_id:
            logger.warning(f"Status update failed: User {user.email} is not assigned engineer for ticket {ticket.ticket_id}")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the assigned engineer can update the status to In Progress, Resolved, or On Hold.",
            )
        # Add more granular rules if needed (e.g., must be 'in_progress' or 'assigned' before 'resolved')
        if new_status == TicketStatus.resolved and current_status not in [TicketStatus.in_progress, TicketStatus.assigned, TicketStatus.on_hold, TicketStatus.reopened]: # Allow resolve from reopened too?
             raise HTTPException(status_code=400, detail=f"Ticket cannot be resolved directly from status '{current_status}'.")
        if new_status == TicketStatus.in_progress and current_status not in [TicketStatus.assigned, TicketStatus.on_hold, TicketStatus.reopened]: # Allow progress from reopened
             raise HTTPException(status_code=400, detail=f"Ticket cannot be set to In Progress from status '{current_status}'.")

    # Add rules for other roles/statuses if necessary (e.g., manager closing)
    # elif new_status == TicketStatus.closed and user.role == UserRole.manager:
    #     if current_status != TicketStatus.resolved:
    #          raise HTTPException(status_code=400, detail="Only resolved tickets can be closed.")
    #     pass # Allow manager to close resolved tickets

    else:
        # Block transitions not explicitly allowed by logic above
        logger.warning(f"Status update failed: Invalid transition from {current_status} to {new_status} attempted by {user.email} (Role: {user.role}) for ticket {ticket.ticket_id}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status transition from '{current_status}' to '{new_status}' is not allowed for your role.",
        )

    if not note or len(note) < 5:
         logger.warning(f"Status update failed for ticket {ticket.ticket_id}: Note missing or too short.")
         raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An action note (min 5 chars) is required to update the status.",
         )


    # --- Update Ticket (Sync) ---
    ticket.status = new_status
    ticket.updated_at = datetime.utcnow()

    # --- Create Action Log (Sync) ---
    log_entry = TicketActionLog(
        ticket_id=ticket.ticket_id,
        updated_by_id=user.user_id, # User performing action
        action_note=note,
        status_change=new_status, # Log the new status
    )
    session.add(log_entry)
    session.add(ticket) # Add updated ticket

    # --- Commit changes (Sync) ---
    try:
        session.commit()
        session.refresh(ticket)
        session.refresh(log_entry)
        logger.info(f"Ticket {ticket.ticket_id} status updated successfully to {new_status}")
    except Exception as e:
         logger.error(f"Error committing status update for ticket {ticket.ticket_id}: {e}", exc_info=True)
         session.rollback()
         raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Database error during status update.")


    # --- Call MOCK Notifications on Resolution (Sync - NO await) ---
    if new_status == TicketStatus.resolved:
        # Need creator object for email
        creator = session.get(User, ticket.created_by_id)
        if creator:
            try:
                 notification_service.send_notification(
                    to=creator.email,
                    message=f"Your ticket #{ticket.ticket_id} ('{ticket.issue_description[:30]}...') has been resolved. You can provide feedback or reopen if needed.",
                )
            except Exception as notify_exc:
                 logger.error(f"Failed to send mock resolution notification for ticket {ticket.ticket_id}: {notify_exc}", exc_info=True)
        else:
             logger.warning(f"Could not find creator (ID: {ticket.created_by_id}) to notify for resolved ticket {ticket.ticket_id}")


    return ticket


# --- reopen_ticket is SYNC ---
def reopen_ticket(session: Session, ticket: Ticket, user: User, note: str) -> Ticket: # <--- Removed async
    """Allows customer to reopen ticket. SYNC."""
    logger.info(f"Attempting to reopen ticket {ticket.ticket_id} by user {user.email}")
    # --- Validation ---
    if ticket.status not in [TicketStatus.resolved, TicketStatus.closed]:
        logger.warning(f"Reopen failed: Ticket {ticket.ticket_id} has invalid status {ticket.status}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Ticket #{ticket.ticket_id} cannot be reopened (status: {ticket.status}).",
        )
    if ticket.created_by_id != user.user_id:
        logger.warning(f"Reopen failed: User {user.email} is not the creator of ticket {ticket.ticket_id}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the ticket creator can reopen the ticket.",
        )
    if not note or len(note) < 5:
         logger.warning(f"Reopen failed for ticket {ticket.ticket_id}: Note is missing or too short.")
         raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A note (min 5 chars) explaining the reason is required to reopen the ticket.",
         )

    # --- Update Ticket (Sync) ---
    ticket.status = TicketStatus.reopened
    ticket.assigned_to_id = None # Clear assignee, goes back to unassigned queue
    ticket.updated_at = datetime.utcnow()

    # --- Create Action Log (Sync) ---
    log_entry = TicketActionLog(
        ticket_id=ticket.ticket_id,
        updated_by_id=user.user_id, # Customer performed the action
        action_note=f"Ticket reopened by customer. Reason: {note}",
        status_change=TicketStatus.reopened,
    )
    session.add(log_entry)
    session.add(ticket) # Add updated ticket

    # --- Commit changes (Sync) ---
    try:
        session.commit()
        session.refresh(ticket)
        session.refresh(log_entry)
        logger.info(f"Ticket {ticket.ticket_id} reopened successfully by {user.email}")
    except Exception as e:
        logger.error(f"Error committing reopen for ticket {ticket.ticket_id}: {e}", exc_info=True)
        session.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Database error during reopen.")

    # --- Call MOCK Notification to Agents/Managers (Sync - NO await) ---
    try:
        notification_service.send_notification(
            to="agent_manager_group@nexdesk.com", # Placeholder group
            message=f"Ticket #{ticket.ticket_id} has been reopened by customer {user.name} ({user.email}). Reason: {note}",
        )
    except Exception as notify_exc:
         logger.error(f"Failed to send mock reopen notification for ticket {ticket.ticket_id}: {notify_exc}", exc_info=True)

    return ticket

