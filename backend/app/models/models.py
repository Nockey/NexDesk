from typing import Optional, List
from datetime import datetime, date
from sqlmodel import SQLModel, Field, Relationship, Column, Index, UniqueConstraint, CheckConstraint
from sqlalchemy import Text, Integer, ForeignKey
from enum import Enum
from pydantic import ConfigDict
# ============================================
# ENUMS (Type-safe values)
# ============================================

class UserRole(str, Enum):
    customer = "customer"
    agent = "agent"
    engineer = "engineer"
    manager = "manager"
    admin = "admin"

class TicketStatus(str, Enum):
    new = "new"
    assigned = "assigned"
    in_progress = "in_progress"
    awaiting_customer = "awaiting_customer"
    on_hold = "on_hold"
    resolved = "resolved"
    closed = "closed"
    reopened = "reopened"

class TicketPriority(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"

class TicketSeverity(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"

class ActionType(str, Enum):
    created = "created"
    status_changed = "status_changed"
    assigned = "assigned"
    priority_changed = "priority_changed"
    comment_added = "comment_added"
    attachment_added = "attachment_added"
    reopened = "reopened"
    closed = "closed"

# ============================================
# CORE TABLES
# ============================================

class User(SQLModel, table=True):
    """User management with security features"""
    __tablename__ = "users"
    
    # Primary Key
    user_id: Optional[int] = Field(default=None, primary_key=True)
    
    # Basic Info
    name: str = Field(max_length=100, index=True)
    email: str = Field(unique=True, max_length=255, index=True)
    password_hash: str = Field(max_length=512)
    role: UserRole = Field(default=UserRole.customer, index=True)
    
    # Contact
    contact_number: Optional[str] = Field(default=None, max_length=20)
    location: Optional[str] = Field(default=None, max_length=100)
    department: Optional[str] = Field(default=None, max_length=100)
    
    # Security Features
    email_verified: bool = Field(default=False, index=True)
    verification_token: Optional[str] = Field(default=None, max_length=64, unique=True)
    verification_token_expires: Optional[datetime] = Field(default=None)
    
    account_locked: bool = Field(default=False, index=True)
    locked_until: Optional[datetime] = Field(default=None)
    failed_login_attempts: int = Field(default=0)
    last_failed_login: Optional[datetime] = Field(default=None)
    
    password_reset_token: Optional[str] = Field(default=None, max_length=64, unique=True)
    password_reset_expires: Optional[datetime] = Field(default=None)
    last_password_change: Optional[datetime] = Field(default=None)
    
    # Two-Factor Authentication
    two_factor_enabled: bool = Field(default=False)
    two_factor_secret: Optional[str] = Field(default=None, max_length=32)
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    last_login_at: Optional[datetime] = Field(default=None)
    
    # Soft Delete
    is_deleted: bool = Field(default=False, index=True)
    deleted_at: Optional[datetime] = Field(default=None)
    
    # Relationships
    created_tickets: List["Ticket"] = Relationship(
        back_populates="customer",
        sa_relationship_kwargs={"foreign_keys": "[Ticket.customer_id]"}
    )
    assigned_tickets: List["Ticket"] = Relationship(
        back_populates="assigned_engineer",
        sa_relationship_kwargs={"foreign_keys": "[Ticket.assigned_to]"}
    )
    comments: List["TicketComment"] = Relationship(back_populates="author")
    action_logs: List["TicketActionLog"] = Relationship(back_populates="user")
    sessions: List["UserSession"] = Relationship(back_populates="user")


class UserSession(SQLModel, table=True):
    """Track user sessions for JWT invalidation"""
    __tablename__ = "user_sessions"
    
    session_id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.user_id", index=True)
    
    token_jti: str = Field(unique=True, max_length=64, index=True)
    refresh_token: Optional[str] = Field(default=None, max_length=512, unique=True)
    
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    expires_at: datetime = Field(index=True)
    last_activity: datetime = Field(default_factory=datetime.utcnow)
    
    ip_address: str = Field(max_length=45)
    user_agent: Optional[str] = Field(max_length=500)
    device_type: Optional[str] = Field(max_length=50)
    
    revoked: bool = Field(default=False, index=True)
    revoked_at: Optional[datetime] = Field(default=None)
    revoke_reason: Optional[str] = Field(max_length=100)
    
    user: User = Relationship(back_populates="sessions")


class LoginAttempt(SQLModel, table=True):
    """Rate limiting & brute force protection"""
    __tablename__ = "login_attempts"
    
    attempt_id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(max_length=255, index=True)
    ip_address: str = Field(max_length=45, index=True)
    
    success: bool = Field(default=False, index=True)
    failure_reason: Optional[str] = Field(max_length=100)
    
    attempted_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    user_agent: Optional[str] = Field(max_length=500)


class IssueCategory(SQLModel, table=True):
    """Ticket categories"""
    __tablename__ = "issue_categories"
    
    category_id: Optional[int] = Field(default=None, primary_key=True)
    category_name: str = Field(unique=True, max_length=50, index=True)
    description: Optional[str] = Field(default=None, max_length=255)
    icon: Optional[str] = Field(default=None, max_length=50)
    
    display_order: int = Field(default=0)
    is_active: bool = Field(default=True, index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    is_deleted: bool = Field(default=False, index=True)
    deleted_at: Optional[datetime] = Field(default=None)
    
    tickets: List["Ticket"] = Relationship(back_populates="category")


class SlaRule(SQLModel, table=True):
    """SLA rules with business hours support"""
    __tablename__ = "sla_rules"
    
    sla_id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(max_length=100, unique=True)
    
    priority: Optional[TicketPriority] = Field(default=None, index=True)
    
    response_time_hours: int = Field(description="First response SLA")
    resolution_time_hours: int = Field(description="Full resolution SLA")
    
    business_hours_only: bool = Field(default=True)
    business_start_hour: int = Field(default=9)
    business_end_hour: int = Field(default=17)
    business_days: str = Field(default="1,2,3,4,5")
    
    is_active: bool = Field(default=True, index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    tickets: List["Ticket"] = Relationship(back_populates="sla_rule")


class Ticket(SQLModel, table=True):
    """Main ticket table - OPTIMIZED & SECURE"""
    __tablename__ = "tickets"
    
    model_config = ConfigDict(
        json_encoders={
            datetime: lambda v: v.isoformat() if v else None
        }
    )
    ticket_id: Optional[int] = Field(default=None, primary_key=True)
    
    issue_description: str = Field(max_length=2000)
    resolution_summary: Optional[str] = Field(default=None, max_length=2000)
    
    customer_id: int = Field(foreign_key="users.user_id", index=True)
    category_id: int = Field(foreign_key="issue_categories.category_id", index=True)
    assigned_to: Optional[int] = Field(default=None, foreign_key="users.user_id", index=True)
    sla_id: Optional[int] = Field(None, foreign_key="sla_rules.sla_id")

    
    status: TicketStatus = Field(default=TicketStatus.new, index=True)
    priority: TicketPriority = Field(default=TicketPriority.low, index=True)
    severity: TicketSeverity = Field(default=TicketSeverity.low)
    
    first_response_at: Optional[datetime] = Field(default=None)
    first_response_sla_breached: bool = Field(default=False, index=True)
    resolution_sla_breached: bool = Field(default=False, index=True)
    sla_breach_time: Optional[datetime] = Field(default=None)
    
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    assigned_at: Optional[datetime] = Field(default=None)
    resolved_at: Optional[datetime] = Field(default=None)
    closed_at: Optional[datetime] = Field(default=None)
    reopened_at: Optional[datetime] = Field(default=None)
    
    response_time_hours: Optional[float] = Field(default=None)
    resolution_time_hours: Optional[float] = Field(default=None)
    reopen_count: int = Field(default=0)
    
    is_deleted: bool = Field(default=False, index=True)
    deleted_at: Optional[datetime] = Field(default=None)
    
    customer: User = Relationship(
        back_populates="created_tickets",
        sa_relationship_kwargs={"foreign_keys": "[Ticket.customer_id]"}
    )
    assigned_engineer: Optional[User] = Relationship(
        back_populates="assigned_tickets",
        sa_relationship_kwargs={"foreign_keys": "[Ticket.assigned_to]"}
    )
    category: IssueCategory = Relationship(back_populates="tickets")
    sla_rule: SlaRule = Relationship(back_populates="tickets")
    comments: List["TicketComment"] = Relationship(back_populates="ticket")
    attachments: List["TicketAttachment"] = Relationship(back_populates="ticket")
    action_logs: List["TicketActionLog"] = Relationship(back_populates="ticket")
    feedback: Optional["CustomerFeedback"] = Relationship(back_populates="ticket")
    tags: List["TicketTag"] = Relationship(back_populates="ticket")
    ai_classifications: List["AiClassification"] = Relationship(back_populates="ticket")


class TicketComment(SQLModel, table=True):
    """Conversation/comments on tickets"""
    __tablename__ = "ticket_comments"
    
    comment_id: Optional[int] = Field(default=None, primary_key=True)
    ticket_id: int = Field(foreign_key="tickets.ticket_id", index=True)
    user_id: int = Field(foreign_key="users.user_id")
    parent_comment_id: Optional[int] = Field(default=None, foreign_key="ticket_comments.comment_id")
    
    content: str = Field(max_length=10000)
    content_type: str = Field(max_length=20, default="text")
    
    is_internal: bool = Field(default=False, index=True)
    is_solution: bool = Field(default=False)
    
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    updated_at: Optional[datetime] = Field(default=None)
    edited: bool = Field(default=False)
    
    is_deleted: bool = Field(default=False, index=True)
    deleted_at: Optional[datetime] = Field(default=None)
    
    email_message_id: Optional[str] = Field(default=None, max_length=255)
    
    ticket: Ticket = Relationship(back_populates="comments")
    author: User = Relationship(back_populates="comments")
    attachments: List["TicketAttachment"] = Relationship(back_populates="comment")


class TicketAttachment(SQLModel, table=True):
    """File attachments with security"""
    __tablename__ = "ticket_attachments"
    
    attachment_id: Optional[int] = Field(default=None, primary_key=True)
    ticket_id: int = Field(foreign_key="tickets.ticket_id", index=True)
    comment_id: Optional[int] = Field(default=None, foreign_key="ticket_comments.comment_id")
    uploaded_by: int = Field(foreign_key="users.user_id")
    
    original_filename: str = Field(max_length=255)
    stored_filename: str = Field(max_length=255, unique=True)
    file_size: int = Field(description="Size in bytes")
    mime_type: str = Field(max_length=100)
    file_hash: str = Field(max_length=64, index=True)
    
    storage_provider: str = Field(max_length=20, default="local")
    storage_path: str = Field(max_length=500)
    storage_url: Optional[str] = Field(max_length=500)
    url_expires_at: Optional[datetime] = Field(default=None)
    
    virus_scanned: bool = Field(default=False)
    scan_result: Optional[str] = Field(max_length=50)
    scan_date: Optional[datetime] = Field(default=None)
    is_safe: bool = Field(default=True, index=True)
    
    uploaded_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    
    is_deleted: bool = Field(default=False, index=True)
    deleted_at: Optional[datetime] = Field(default=None)
    
    ticket: Ticket = Relationship(back_populates="attachments")
    comment: Optional[TicketComment] = Relationship(back_populates="attachments")


class TicketActionLog(SQLModel, table=True):
    """Audit trail"""
    __tablename__ = "ticket_action_logs"
    
    log_id: Optional[int] = Field(default=None, primary_key=True)
    ticket_id: int = Field(foreign_key="tickets.ticket_id", index=True)
    user_id: int = Field(foreign_key="users.user_id")
    
    action_type: str = Field(max_length=50)
    field_name: Optional[str] = Field(max_length=50)
    old_value: Optional[str] = Field(max_length=500)
    new_value: Optional[str] = Field(max_length=500)
    action_note: Optional[str] = Field(max_length=1000)
    
    ip_address: Optional[str] = Field(max_length=45)
    user_agent: Optional[str] = Field(max_length=500)
    request_id: Optional[str] = Field(max_length=64)
    
    timestamp: datetime = Field(default_factory=datetime.utcnow, index=True)
    
    ticket: Ticket = Relationship(back_populates="action_logs")
    user: User = Relationship(back_populates="action_logs")


class CustomerFeedback(SQLModel, table=True):
    """Customer satisfaction tracking"""
    __tablename__ = "customer_feedback"
    
    feedback_id: Optional[int] = Field(default=None, primary_key=True)
    ticket_id: int = Field(unique=True, foreign_key="tickets.ticket_id", index=True)
    
    rating: int = Field(ge=1, le=5, description="1-5 stars")
    comment: Optional[str] = Field(default=None, max_length=1000)
    
    response_time_rating: Optional[int] = Field(default=None, ge=1, le=5)
    resolution_quality_rating: Optional[int] = Field(default=None, ge=1, le=5)
    agent_professionalism_rating: Optional[int] = Field(default=None, ge=1, le=5)
    
    submitted_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    
    ticket: Ticket = Relationship(back_populates="feedback")


class Tag(SQLModel, table=True):
    """Flexible tagging system"""
    __tablename__ = "tags"
    
    tag_id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(unique=True, max_length=50, index=True)
    slug: str = Field(unique=True, max_length=50, index=True)
    color: str = Field(max_length=7, default="#3b82f6")
    description: Optional[str] = Field(max_length=200)
    
    is_system: bool = Field(default=False)
    usage_count: int = Field(default=0, index=True)
    
    created_at: datetime = Field(default_factory=datetime.utcnow)
    is_active: bool = Field(default=True, index=True)
    
    ticket_tags: List["TicketTag"] = Relationship(back_populates="tag")


class TicketTag(SQLModel, table=True):
    """Many-to-many: Tickets ↔ Tags"""
    __tablename__ = "ticket_tags"
    
    ticket_id: int = Field(foreign_key="tickets.ticket_id", primary_key=True)
    tag_id: int = Field(foreign_key="tags.tag_id", primary_key=True)
    
    tagged_at: datetime = Field(default_factory=datetime.utcnow)
    tagged_by: int = Field(foreign_key="users.user_id")
    
    ticket: Ticket = Relationship(back_populates="tags")
    tag: Tag = Relationship(back_populates="ticket_tags")

class AiClassification(SQLModel, table=True):
    """Store AI classification predictions for tickets"""
    __tablename__ = "ai_classifications"
    
    classification_id: Optional[int] = Field(default=None, primary_key=True)
    ticket_id: int = Field(foreign_key="tickets.ticket_id", index=True)
    category_id: Optional[int] = Field(default=None, foreign_key="issue_categories.category_id")
    
    suggested_severity: Optional[TicketSeverity] = Field(default=None)
    suggested_priority: Optional[TicketPriority] = Field(default=None)
    suggestion_reason: Optional[str] = Field(max_length=1000)
    confidence_score: Optional[float] = Field(default=None)
    
    prompt_used: Optional[str] = Field(max_length=2000)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    ticket: Ticket = Relationship(back_populates="ai_classifications")

class DailyMetrics(SQLModel, table=True):
    """Pre-computed daily metrics for fast dashboards"""
    __tablename__ = "daily_metrics"
    
    metric_id: Optional[int] = Field(default=None, primary_key=True)
    metric_date: date = Field(unique=True, index=True)
    
    total_tickets_created: int = Field(default=0)
    total_tickets_resolved: int = Field(default=0)
    total_tickets_closed: int = Field(default=0)
    tickets_reopened: int = Field(default=0)
    
    sla_compliance_rate: float = Field(default=0.0)
    avg_first_response_hours: float = Field(default=0.0)
    avg_resolution_hours: float = Field(default=0.0)
    
    avg_customer_satisfaction: float = Field(default=0.0)
    total_feedback_received: int = Field(default=0)
    
    critical_tickets: int = Field(default=0)
    high_priority_tickets: int = Field(default=0)
    
    calculated_at: datetime = Field(default_factory=datetime.utcnow)


# ============================================
# PYDANTIC SCHEMAS (API Request/Response)
# ============================================

class UserCreate(SQLModel):
    name: str
    email: str
    password: str
    role: UserRole = UserRole.customer
    contact_number: Optional[str] = None
    location: Optional[str] = None

class UserRead(SQLModel):
    user_id: int
    name: str
    email: str
    role: UserRole
    contact_number: Optional[str]
    location: Optional[str]
    email_verified: bool
    created_at: datetime

class TicketCreate(SQLModel):
    issue_description: str
    category_name: str
    severity: TicketSeverity = TicketSeverity.low
    priority: TicketPriority = TicketPriority.low

class TicketRead(SQLModel):
    ticket_id: int
    issue_description: str
    customer_id: int
    category_id: int
    assigned_to: Optional[int]
    status: TicketStatus
    priority: TicketPriority
    severity: TicketSeverity
    created_at: datetime
    updated_at: datetime

class TicketUpdate(SQLModel):
    status: TicketStatus
    action_note: str

class TicketAssign(SQLModel):
    engineer_id: int

class FeedbackRead(SQLModel):
    """Feedback response schema"""
    feedback_id: int
    ticket_id: int
    rating: int
    comment: Optional[str] = None
    submitted_at: datetime
    
    class Config:
        from_attributes = True


class FeedbackCreate(SQLModel):
    """Create feedback request"""
    rating: int = Field(ge=1, le=5)
    comment: Optional[str] = None


class Token(SQLModel):
    access_token: str
    token_type: str = "bearer"

class TokenData(SQLModel):
    email: str
    role: UserRole

# ============================================
# PYDANTIC SCHEMAS (API Request/Response)
# ============================================

class UserRead(SQLModel):
    """User response schema"""
    user_id: int
    name: str
    email: str
    role: UserRole
    contact_number: Optional[str] = None
    location: Optional[str] = None
    email_verified: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class IssueCategoryRead(SQLModel):
    """Category response schema"""
    category_id: int
    category_name: str
    description: Optional[str] = None
    
    class Config:
        from_attributes = True


class TicketCreate(SQLModel):
    """Create ticket request"""
    issue_description: str = Field(min_length=10, max_length=2000)
    category_name: str
    severity: TicketSeverity = TicketSeverity.low
    priority: TicketPriority = TicketPriority.low


class TicketRead(SQLModel):
    """Ticket response schema"""
    ticket_id: int
    issue_description: str
    customer_id: int
    category_id: int
    assigned_to: Optional[int] = None
    status: TicketStatus
    priority: TicketPriority
    severity: TicketSeverity
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class TicketAssignRequest(SQLModel):
    """Assign ticket request"""
    engineer_id: int


class TicketStatusUpdateRequest(SQLModel):
    """Update ticket status request"""
    status: TicketStatus
    note: str = Field(min_length=5)


class TicketReopenRequest(SQLModel):
    """Reopen ticket request"""
    note: str = Field(min_length=5)


class Token(SQLModel):
    """JWT token response"""
    access_token: str
    token_type: str = "bearer"


class TokenData(SQLModel):
    """Token payload data"""
    email: str
    role: UserRole
