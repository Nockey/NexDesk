# backend/app/api/endpoints/dashboard.py
import logging
from typing import List
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select, func

from app.api.dependencies import get_session, get_current_user
from app.models.models import User, Ticket, TicketStatus, UserRole, SlaRule
from app.models.schemas import DashboardStats, SlaTicketInfo, TeamPerformanceEntry

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/stats", response_model=DashboardStats)
def get_dashboard_stats(
    *,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user) # Manager access check
):
    """
    Get basic ticket count statistics for the manager dashboard.
    Protected: Accessible by managers.
    """
    if current_user.role != UserRole.manager:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")
    logger.info(f"Manager {current_user.email} requesting dashboard stats.")

    # Efficiently count tickets by status using SQLModel/SQLAlchemy grouping
    try:
        counts = session.exec(
            select(Ticket.status, func.count(Ticket.ticket_id))
            .group_by(Ticket.status)
        ).all()

        # Convert list of tuples [(status, count), ...] into a dictionary
        status_counts = {status: count for status, count in counts}

        stats = DashboardStats(
            total_tickets=sum(status_counts.values()),
            new_tickets=status_counts.get(TicketStatus.new, 0),
            reopened_tickets=status_counts.get(TicketStatus.reopened, 0),
            assigned_tickets=status_counts.get(TicketStatus.assigned, 0),
            in_progress_tickets=status_counts.get(TicketStatus.in_progress, 0),
            on_hold_tickets=status_counts.get(TicketStatus.on_hold, 0),
            resolved_tickets=status_counts.get(TicketStatus.resolved, 0),
            closed_tickets=status_counts.get(TicketStatus.closed, 0),
        )
        logger.info(f"Dashboard stats calculated: {stats.model_dump()}") # Use model_dump() for Pydantic V2
        return stats
    except Exception as e:
        logger.error(f"Error calculating dashboard stats: {e}", exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Could not calculate statistics.")


@router.get("/sla-report", response_model=List[SlaTicketInfo])
def get_sla_report(
    *,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user) # Manager access check
):
    """
    Get a list of open tickets with SLA breach status (calculated on the fly).
    Protected: Accessible by managers.
    """
    if current_user.role != UserRole.manager:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")
    logger.info(f"Manager {current_user.email} requesting SLA report.")

    try:
        # 1. Fetch all SLA rules into a dictionary for quick lookup
        sla_rules_query = select(SlaRule)
        sla_rules_list = session.exec(sla_rules_query).all()
        sla_lookup = {(rule.severity, rule.priority): rule.time_limit_hr for rule in sla_rules_list}
        if not sla_lookup:
            logger.warning("No SLA rules found in the database. SLA report may be inaccurate.")

        # 2. Fetch open tickets
        open_statuses = [
            TicketStatus.new, TicketStatus.reopened, TicketStatus.assigned,
            TicketStatus.in_progress, TicketStatus.on_hold
        ]
        open_tickets_statement = select(Ticket).where(Ticket.status.in_(open_statuses)).order_by(Ticket.created_at)
        open_tickets = session.exec(open_tickets_statement).all()
        logger.info(f"Found {len(open_tickets)} open tickets for SLA report.")

        # 3. Process tickets and calculate breach status
        now = datetime.utcnow()
        sla_report: List[SlaTicketInfo] = []

        for ticket in open_tickets:
            sla_hours = sla_lookup.get((ticket.severity, ticket.priority))
            is_breached = False
            if sla_hours is not None and ticket.created_at is not None:
                try:
                     ticket_created_at = ticket.created_at.replace(tzinfo=None) if ticket.created_at.tzinfo else ticket.created_at
                     deadline = ticket_created_at + timedelta(hours=sla_hours)
                     if now > deadline:
                         is_breached = True
                except TypeError as te:
                     logger.error(f"Error calculating deadline for ticket {ticket.ticket_id}: {te}. Check created_at type.", exc_info=True)
                     is_breached = False
            elif sla_hours is None:
                 logger.debug(f"No matching SLA rule found for ticket {ticket.ticket_id} (Severity: {ticket.severity}, Priority: {ticket.priority})")
            elif ticket.created_at is None:
                logger.warning(f"Ticket {ticket.ticket_id} has null created_at, cannot calculate SLA breach.")

            # --- CORRECT Pydantic V2 Method using Dictionary ---
            try:
                # 1. Create a dictionary from the ticket model instance
                #    Iterate through fields defined in SlaTicketInfo to get data from the ticket ORM object
                ticket_data = {}
                for field_name in SlaTicketInfo.model_fields:
                    if field_name != 'sla_breached' and hasattr(ticket, field_name):
                         # Copy attribute from ORM object if it exists and is needed by the schema
                         ticket_data[field_name] = getattr(ticket, field_name)
                    # Handle nested models like 'feedback' if needed - SQLModel might load them automatically
                    elif field_name == 'feedback' and hasattr(ticket, 'feedback') and ticket.feedback:
                         # Assuming FeedbackRead schema exists and matches
                         # ticket_data['feedback'] = FeedbackRead.model_validate(ticket.feedback) # Validate nested if necessary
                         ticket_data['feedback'] = ticket.feedback # Rely on Pydantic's recursive validation

                # 2. Add the calculated field to the dictionary
                ticket_data['sla_breached'] = is_breached

                # 3. Validate the complete dictionary
                ticket_info = SlaTicketInfo.model_validate(ticket_data)
                sla_report.append(ticket_info)
            # ----------------------------------------------------
            except Exception as model_exc:
                 logger.error(f"Error validating SlaTicketInfo for ticket {ticket.ticket_id} with data: {ticket_data if 'ticket_data' in locals() else 'N/A'}: {model_exc}", exc_info=True)


        logger.info(f"SLA report generated with {len(sla_report)} entries.")
        return sla_report

    except Exception as e:
        logger.error(f"Error generating SLA report: {e}", exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Could not generate SLA report.")


@router.get("/team-performance", response_model=List[TeamPerformanceEntry])
def get_team_performance(
    *,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user) # Manager access check
):
    """
    Get basic team performance stats (resolved count per engineer).
    Protected: Accessible by managers.
    """
    if current_user.role != UserRole.manager:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")
    logger.info(f"Manager {current_user.email} requesting team performance report.")

    try:
        # Query to count resolved tickets grouped by the assigned engineer
        performance_query = (
            select(
                User.user_id,
                User.name,
                func.count(Ticket.ticket_id).label("resolved_count")
            )
            .join(Ticket, User.user_id == Ticket.assigned_to_id, isouter=False)
            .where(User.role == UserRole.engineer)
            .where(Ticket.status.in_([TicketStatus.resolved, TicketStatus.closed]))
            .group_by(User.user_id, User.name)
            .order_by(func.count(Ticket.ticket_id).desc())
        )

        results = session.exec(performance_query).all()
        logger.info(f"Found {len(results)} engineers with resolved tickets.")

        performance_list = [
            TeamPerformanceEntry(
                engineer_id=eng_id,
                engineer_name=name,
                resolved_count=count
            ) for eng_id, name, count in results
        ]

        logger.info(f"Team performance report generated with {len(performance_list)} entries.")
        return performance_list
    except Exception as e:
        logger.error(f"Error generating team performance report: {e}", exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Could not generate team performance report.")

