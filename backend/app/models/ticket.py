"""
Ticket Management models
टिकट मॅनेजमेंट मॉडेल्स
"""
import enum
from uuid import uuid4
from datetime import datetime
from sqlalchemy import String, Boolean, Enum, ForeignKey, Text, Integer, DateTime, JSON, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, TimestampMixin


class TicketStatus(str, enum.Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    PENDING_USER = "pending_user"
    PENDING_VENDOR = "pending_vendor"
    RESOLVED = "resolved"
    CLOSED = "closed"
    REOPENED = "reopened"


class TicketPriority(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"
    URGENT = "urgent"


class TicketSource(str, enum.Enum):
    EMAIL = "email"
    PORTAL = "portal"
    PHONE = "phone"
    CHAT = "chat"
    MONITORING = "monitoring"
    MANUAL = "manual"
    API = "api"


class TicketCategory(Base, TimestampMixin):
    __tablename__ = "ticket_categories"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    parent_id: Mapped[str] = mapped_column(String(36), ForeignKey("ticket_categories.id"), nullable=True)
    sla_hours: Mapped[int] = mapped_column(Integer, default=24, nullable=False)
    default_priority: Mapped[TicketPriority] = mapped_column(Enum(TicketPriority), default=TicketPriority.MEDIUM, nullable=False)
    default_assignee_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    color: Mapped[str] = mapped_column(String(7), nullable=True)  # Hex color

    # Relationships
    parent = relationship("TicketCategory", remote_side=[id], back_populates="children")
    children = relationship("TicketCategory", back_populates="parent")
    default_assignee = relationship("User", foreign_keys=[default_assignee_id])
    tickets = relationship("Ticket", back_populates="category")


class Ticket(Base, TimestampMixin):
    __tablename__ = "tickets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    ticket_number: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    status: Mapped[TicketStatus] = mapped_column(Enum(TicketStatus), default=TicketStatus.OPEN, index=True, nullable=False)
    priority: Mapped[TicketPriority] = mapped_column(Enum(TicketPriority), default=TicketPriority.MEDIUM, index=True, nullable=False)
    source: Mapped[TicketSource] = mapped_column(Enum(TicketSource), default=TicketSource.MANUAL, nullable=False)
    category_id: Mapped[str] = mapped_column(String(36), ForeignKey("ticket_categories.id"), index=True, nullable=True)
    creator_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    assignee_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), index=True, nullable=True)
    computer_id: Mapped[str] = mapped_column(String(36), ForeignKey("computers.id"), index=True, nullable=True)
    site_id: Mapped[str] = mapped_column(String(36), ForeignKey("sites.id"), nullable=True)
    due_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    first_response_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    sla_breach_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    tags: Mapped[list] = mapped_column(JSON, nullable=True)
    custom_fields: Mapped[dict] = mapped_column(JSON, nullable=True)
    satisfaction_rating: Mapped[int] = mapped_column(Integer, nullable=True)  # 1-5
    satisfaction_comment: Mapped[str] = mapped_column(Text, nullable=True)

    # Relationships
    category = relationship("TicketCategory", back_populates="tickets")
    creator = relationship("User", foreign_keys=[creator_id], back_populates="created_tickets")
    assignee = relationship("User", foreign_keys=[assignee_id], back_populates="assigned_tickets")
    computer = relationship("Computer", back_populates="tickets")
    site = relationship("Site")
    comments = relationship("TicketComment", back_populates="ticket", cascade="all, delete-orphan")
    attachments = relationship("TicketAttachment", back_populates="ticket", cascade="all, delete-orphan")

    __table_args__ = (
        Index('ix_ticket_assignee_status', 'assignee_id', 'status'),
        Index('ix_ticket_computer_status', 'computer_id', 'status'),
    )


class TicketComment(Base, TimestampMixin):
    __tablename__ = "ticket_comments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    ticket_id: Mapped[str] = mapped_column(String(36), ForeignKey("tickets.id"), index=True, nullable=False)
    author_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    is_internal: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)  # Internal note vs public comment
    is_system: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)  # System generated

    # Relationships
    ticket = relationship("Ticket", back_populates="comments")
    author = relationship("User")
    attachments = relationship("TicketAttachment", back_populates="comment", cascade="all, delete-orphan")


class TicketAttachment(Base, TimestampMixin):
    __tablename__ = "ticket_attachments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    ticket_id: Mapped[str] = mapped_column(String(36), ForeignKey("tickets.id"), index=True, nullable=False)
    comment_id: Mapped[str] = mapped_column(String(36), ForeignKey("ticket_comments.id"), nullable=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=True)
    uploaded_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)

    # Relationships
    ticket = relationship("Ticket", back_populates="attachments")
    comment = relationship("TicketComment", back_populates="attachments")
    uploader = relationship("User", foreign_keys=[uploaded_by])


class SLAConfig(Base, TimestampMixin):
    __tablename__ = "sla_configs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    priority: Mapped[TicketPriority] = mapped_column(Enum(TicketPriority), nullable=False)
    response_time_hours: Mapped[int] = mapped_column(Integer, nullable=False)  # First response
    resolution_time_hours: Mapped[int] = mapped_column(Integer, nullable=False)  # Full resolution
    business_hours_only: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    business_hours_start: Mapped[str] = mapped_column(String(10), nullable=True)  # HH:MM
    business_hours_end: Mapped[str] = mapped_column(String(10), nullable=True)
    business_days: Mapped[list] = mapped_column(JSON, nullable=True)  # [0,1,2,3,4] = Mon-Fri
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class KnowledgeBase(Base, TimestampMixin):
    __tablename__ = "knowledge_base"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    category_id: Mapped[str] = mapped_column(String(36), ForeignKey("ticket_categories.id"), nullable=True)
    author_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    tags: Mapped[list] = mapped_column(JSON, nullable=True)
    view_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    helpful_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    not_helpful_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_internal: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    category = relationship("TicketCategory")
    author = relationship("User")