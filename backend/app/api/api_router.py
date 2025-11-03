from fastapi import APIRouter

from app.api.endpoints import auth, tickets, feedback, dashboard, comments, auth_enhanced

api_router = APIRouter()

# Include authentication routes
api_router.include_router(auth.router, prefix="/auth", tags=["Auth"])

# Include enhanced auth routes (logout, verify-email)
api_router.include_router(auth_enhanced.router, prefix="/auth", tags=["Auth Enhanced"])

# Include core ticket routes
api_router.include_router(tickets.router, prefix="/tickets", tags=["Tickets"])

# Include comments routes
api_router.include_router(comments.router, prefix="/tickets", tags=["Comments"])

# Include feedback routes
api_router.include_router(feedback.router, prefix="/tickets", tags=["Feedback"])

# Include dashboard routes
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["Dashboard"])
