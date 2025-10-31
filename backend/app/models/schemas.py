from typing import Optional, List # Added List
from sqlmodel import SQLModel, Field as SQLModelField
from pydantic import BaseModel, EmailStr, Field as PydanticField, field_validator
from datetime import datetime

# Import Enums from models
from .models import UserRole, TicketStatus, Severity, Priority

# --- Base Schemas ---
class IssueCategoryBase(SQLModel):
    category_name: str = SQLModelField(index=True, unique=True, max_length=100)

class IssueCategoryRead(IssueCategoryBase):
    category_id: int
    class Config: from_attributes = True

# --- Feedback Schemas (Ensure FeedbackRead is defined *before* TicketRead) ---
class FeedbackBase(SQLModel):
    rating: int = SQLModelField(ge=1, le=5) # Rating between 1 and 5
    comment: Optional[str] = None

class FeedbackCreate(FeedbackBase):
    # ticket_id will come from URL path
    pass

class FeedbackRead(FeedbackBase):
    feedback_id: int
    ticket_id: int
    feedback_time: datetime
    class Config: from_attributes = True

# --- User Schemas ---
class UserBase(SQLModel):
    name: str
    email: EmailStr = SQLModelField(unique=True, index=True)
    role: UserRole
    contact_number: Optional[str] = None
    location: Optional[str] = None

class UserCreate(UserBase):
    password: str = PydanticField(min_length=8)

class UserRead(BaseModel):
    user_id: int
    name: str
    email: EmailStr
    role: UserRole
    contact_number: Optional[str] = None
    location: Optional[str] = None
    created_at: datetime
    class Config: from_attributes = True

# --- Ticket Schemas ---
class TicketBase(SQLModel):
    issue_description: str = SQLModelField(min_length=10)

class TicketCreate(BaseModel):
    issue_description: str = PydanticField(min_length=10)
    category_name: str
    severity: Optional[Severity] = Severity.low
    priority: Optional[Priority] = Priority.low
    customer_email: Optional[EmailStr] = None

class TicketRead(BaseModel): # Use Pydantic BaseModel for flexibility
    ticket_id: int
    status: TicketStatus
    severity: Severity
    priority: Priority
    created_at: datetime
    updated_at: datetime
    created_by_id: int
    category_id: int
    assigned_to_id: Optional[int] = None
    issue_description: str # Include from base

    # --- ADD THIS LINE ---
    # Include feedback if it exists (SQLModel handles relationship loading)
    feedback: Optional[FeedbackRead] = None
    # --------------------

    class Config: from_attributes = True

class TicketAssignRequest(BaseModel):
    engineer_id: int

class TicketStatusUpdateRequest(BaseModel):
    status: TicketStatus
    note: str = PydanticField(min_length=5)

class TicketReopenRequest(BaseModel):
    note: str = PydanticField(min_length=5)

# --- Token Schemas ---
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    sub: Optional[str] = None
    name: Optional[str] = None
    role: Optional[UserRole] = None

# --- Dashboard Schemas ---
class DashboardStats(BaseModel):
    total_tickets: int
    new_tickets: int
    reopened_tickets: int
    assigned_tickets: int
    in_progress_tickets: int
    on_hold_tickets: int
    resolved_tickets: int
    closed_tickets: int

class SlaTicketInfo(TicketRead): # Inherits TicketRead, will now also get feedback
    sla_breached: bool

class TeamPerformanceEntry(BaseModel):
    engineer_id: int
    engineer_name: str
    resolved_count: int
    avg_resolution_time_hrs: Optional[float] = None

