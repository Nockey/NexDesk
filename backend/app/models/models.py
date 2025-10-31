from sqlmodel import Field, SQLModel, Relationship, Column, VARCHAR
from typing import Optional
from datetime import datetime
import enum

# --- Enums (as defined in your project docs) ---

class UserRole(str, enum.Enum):
    customer = "customer"
    agent = "agent"
    engineer = "engineer"
    manager = "manager"

class TicketStatus(str, enum.Enum):
    new = "new"
    assigned = "assigned"
    in_progress = "in_progress"
    on_hold = "on_hold"
    resolved = "resolved"
    closed = "closed"
    reopened = "reopened"

class Severity(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"

class Priority(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"

# --- Table Models ---

# User Table
# Stores customers, agents, engineers, and managers
class User(SQLModel, table=True):
    user_id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    email: str = Field(unique=True, index=True)
    role: UserRole
    contact_number: Optional[str] = None
    location: Optional[str] = None
    # We store a hash, never the plain password
    password_hash: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # --- Relationships ---
    # One-to-Many: One User (customer) can create many Tickets
    # [FIX] We must specify 'foreign_keys' to resolve ambiguity
    created_tickets: list["Ticket"] = Relationship(
        back_populates="creator",
        sa_relationship_kwargs={"foreign_keys": "Ticket.created_by_id"}
    )
    
    # One-to-Many: One User (engineer) can be assigned many Tickets
    # [FIX] We must specify 'foreign_keys' to resolve ambiguity
    assigned_tickets: list["Ticket"] = Relationship(
        back_populates="assignee",
        sa_relationship_kwargs={"foreign_keys": "Ticket.assigned_to_id"}
    )

    # One-to-Many: One User can create many Action Logs
    action_logs: list["TicketActionLog"] = Relationship(back_populates="updated_by")


# IssueCategory Table
# Defines the types of issues (e.g., "Connectivity", "Slow Speed")
class IssueCategory(SQLModel, table=True):
    category_id: Optional[int] = Field(default=None, primary_key=True)
    # [FIX] Parameters like 'unique' and 'index' go INSIDE the Column
    # when 'sa_column' is used.
    category_name: str = Field(
        sa_column=Column(VARCHAR(100), unique=True, index=True)
    )

    # One-to-Many: One Category can have many AI Classifications
    ai_classifications: list["AiClassification"] = Relationship(back_populates="suggested_category")

# SlaRule Table
# Defines the business rules for SLAs (e.g., High Priority -> 4 hours)
class SlaRule(SQLModel, table=True):
    rule_id: Optional[int] = Field(default=None, primary_key=True)
    severity: Severity
    priority: Priority
    # Time limit in hours
    time_limit_hr: int

# Ticket Table
# This is the central table for the entire application
class Ticket(SQLModel, table=True):
    ticket_id: Optional[int] = Field(default=None, primary_key=True)
    # Using TEXT for long descriptions
    issue_description: str = Field(sa_column=Column(VARCHAR(2000))) 
    status: TicketStatus = Field(default=TicketStatus.new, index=True)
    severity: Severity = Field(default=Severity.low, index=True)
    priority: Priority = Field(default=Priority.low, index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # --- Foreign Keys ---
    created_by_id: int = Field(foreign_key="user.user_id")
    category_id: int = Field(foreign_key="issuecategory.category_id")
    assigned_to_id: Optional[int] = Field(default=None, foreign_key="user.user_id", index=True)
    
    # --- Relationships ---
    # Many-to-One: Many Tickets are created by one User
    # [FIX] We must specify 'foreign_keys'
    creator: User = Relationship(
        back_populates="created_tickets",
        sa_relationship_kwargs={"foreign_keys": "[Ticket.created_by_id]"}
    )
    
    # Many-to-One: Many Tickets are assigned to one User (engineer)
    # [FIX] We must specify 'foreign_keys'
    assignee: Optional[User] = Relationship(
        back_populates="assigned_tickets",
        sa_relationship_kwargs={"foreign_keys": "[Ticket.assigned_to_id]"}
    )

    # One-to-Many: One Ticket can have many Action Logs
    action_logs: list["TicketActionLog"] = Relationship(back_populates="ticket")
    
    # One-to-Many: One Ticket can have many AI Classifications
    ai_classifications: list["AiClassification"] = Relationship(back_populates="ticket")
    
    # One-to-One: One Ticket can have one Feedback
    # We use 'uselist=False' to define a one-to-one relationship
    feedback: Optional["Feedback"] = Relationship(
        back_populates="ticket",
        sa_relationship_kwargs={"uselist": False}
    )

# TicketActionLog Table
# An audit trail of every change made to a ticket
class TicketActionLog(SQLModel, table=True):
    action_id: Optional[int] = Field(default=None, primary_key=True)
    action_note: str = Field(sa_column=Column(VARCHAR(1000)))
    # What status was it changed to? (e.g., "resolved")
    status_change: Optional[TicketStatus] = None 
    action_time: datetime = Field(default_factory=datetime.utcnow)
    
    # --- Foreign Keys ---
    ticket_id: int = Field(foreign_key="ticket.ticket_id")
    updated_by_id: int = Field(foreign_key="user.user_id")

    # --- Relationships ---
    # Many-to-One: Many logs belong to one Ticket
    ticket: Ticket = Relationship(back_populates="action_logs")
    # Many-to-One: Many logs are created by one User
    updated_by: User = Relationship(back_populates="action_logs")

# Feedback Table
# Stores customer feedback (ratings/comments) for a ticket
class Feedback(SQLModel, table=True):
    feedback_id: Optional[int] = Field(default=None, primary_key=True)
    # Rating from 1 to 5
    rating: int
    comment: Optional[str] = Field(default=None, sa_column=Column(VARCHAR(1000)))
    feedback_time: datetime = Field(default_factory=datetime.utcnow)

    # --- Foreign Keys ---
    # A ticket can only have one feedback, so this key must be unique
    ticket_id: int = Field(foreign_key="ticket.ticket_id", unique=True)
    
    # --- Relationships ---
    # One-to-One: This feedback belongs to one Ticket
    ticket: Ticket = Relationship(back_populates="feedback")

# AiClassification Table
# Stores the (mock) suggestions from the Gen AI
class AiClassification(SQLModel, table=True):
    classification_id: Optional[int] = Field(default=None, primary_key=True)
    suggested_severity: Optional[Severity] = None
    suggestion_reason: str = Field(sa_column=Column(VARCHAR(1000)))
    confidence_score: Optional[float] = None
    # Store the prompt for debugging
    prompt_used: str = Field(sa_column=Column(VARCHAR(2000))) 
    
    # --- Foreign Keys ---
    ticket_id: int = Field(foreign_key="ticket.ticket_id")
    suggested_category_id: Optional[int] = Field(default=None, foreign_key="issuecategory.category_id")

    # --- Relationships ---
    # Many-to-One: Many suggestions belong to one Ticket
    ticket: Ticket = Relationship(back_populates="ai_classifications")
    # Many-to-One: Many suggestions can point to one Category
    suggested_category: Optional[IssueCategory] = Relationship(back_populates="ai_classifications")

