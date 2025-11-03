# backend/app/api/endpoints/dashboard.py
import logging
from typing import List
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select, func

from app.api.dependencies import get_session, get_current_user
from app.models.models import User, Ticket, TicketStatus, UserRole

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/stats")
def get_dashboard_stats(
    *,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Get basic ticket statistics for dashboard"""
    if current_user.role != UserRole.manager:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")
    
    logger.info(f"Manager {current_user.email} requesting dashboard stats.")

    try:
        # Count tickets by status
        counts = session.exec(
            select(Ticket.status, func.count(Ticket.ticket_id))
            .group_by(Ticket.status)
        ).all()
        
        stats = {}
        total = 0
        for status, count in counts:
            stats[status.value] = count
            total += count
        
        stats["total"] = total
        logger.info(f"Dashboard stats calculated: {stats}")
        return stats
        
    except Exception as e:
        logger.error(f"Error calculating dashboard stats: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not calculate statistics."
        )


@router.get("/team-performance")
def get_team_performance(
    *,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Get team performance stats - resolved tickets per engineer"""
    if current_user.role != UserRole.manager:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")
    
    logger.info(f"Manager {current_user.email} requesting team performance.")

    try:
        # Count resolved/closed tickets per engineer
        results = session.exec(
            select(
                User.user_id,
                User.name,
                func.count(Ticket.ticket_id).label("resolved_count")
            )
            .join(Ticket, User.user_id == Ticket.assigned_to)
            .where(User.role == UserRole.engineer)
            .where(Ticket.status.in_([TicketStatus.resolved, TicketStatus.closed]))
            .group_by(User.user_id, User.name)
            .order_by(func.count(Ticket.ticket_id).desc())
        ).all()

        logger.info(f"Found {len(results)} engineers with resolved tickets.")

        performance = []
        for eng_id, name, count in results:
            performance.append({
                "engineer_id": eng_id,
                "engineer_name": name,
                "resolved_count": count
            })

        logger.info(f"Team performance report generated: {len(performance)} entries")
        return performance
        
    except Exception as e:
        logger.error(f"Error generating team performance: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not generate team performance."
        )


@router.get("/open-tickets-count")
def get_open_tickets_count(
    *,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Get count of open tickets by priority"""
    if current_user.role != UserRole.manager:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")
    
    try:
        open_statuses = [
            TicketStatus.new, TicketStatus.assigned, 
            TicketStatus.in_progress, TicketStatus.on_hold, TicketStatus.reopened
        ]
        
        counts = session.exec(
            select(Ticket.priority, func.count(Ticket.ticket_id))
            .where(Ticket.status.in_(open_statuses))
            .group_by(Ticket.priority)
        ).all()
        
        result = {}
        for priority, count in counts:
            result[priority.value] = count
        
        return result
        
    except Exception as e:
        logger.error(f"Error getting open tickets: {e}", exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error fetching data")
