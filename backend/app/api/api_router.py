from fastapi import APIRouter

from app.api.endpoints import auth, tickets, feedback, dashboard # Added feedback, dashboard

api_router = APIRouter()

# Include authentication routes (login, register - though register might be admin-only later)
api_router.include_router(auth.router, prefix="/auth", tags=["Auth"])

# Include core ticket routes (create, assign, status, reopen, helpers)
api_router.include_router(tickets.router, prefix="/tickets", tags=["Tickets"])

# Include feedback routes (submit feedback) - Prefix added here
api_router.include_router(feedback.router, prefix="/tickets", tags=["Feedback"]) # Prefix matches tickets/

# Include dashboard routes (stats, sla, performance)
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["Dashboard"])

