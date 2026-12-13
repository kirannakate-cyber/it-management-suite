"""
Ticket Management endpoints
टिकट मॅनेजमेंट एंडपॉइंट्स
"""
from typing import Optional, List
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, and_
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_active_user, require_role
from app.models.user import User, UserRole
from app.models.computer import Computer
from app.models.ticket import (
    Ticket, TicketComment, TicketCategory, SLAConfig, KnowledgeBase,
    TicketStatus, TicketPriority, TicketSource
)

router = APIRouter()
categories_router = APIRouter()
sla_router = APIRouter()
kb_router = APIRouter()


# ==================== Tickets ====================

@router.get("", response_model=dict)
async def list_tickets(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    status: Optional[TicketStatus] = None,
    priority: Optional[TicketPriority] = None,
    category_id: Optional[str] = None,
    assignee_id: Optional[str] = None,
    computer_id: Optional[str] = None,
    site_id: Optional[str] = None,
    search: Optional[str] = None,
    my_tickets: bool = False,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List tickets with filtering"""
    query = select(Ticket).options(
        selectinload(Ticket.category),
        selectinload(Ticket.assignee),
        selectinload(Ticket.creator),
        selectinload(Ticket.computer),
    )

    if status:
        query = query.where(Ticket.status == status)
    if priority:
        query = query.where(Ticket.priority == priority)
    if category_id:
        query = query.where(Ticket.category_id == category_id)
    if assignee_id:
        query = query.where(Ticket.assignee_id == assignee_id)
    if computer_id:
        query = query.where(Ticket.computer_id == computer_id)
    if site_id:
        query = query.where(Ticket.site_id == site_id)
    if search:
        query = query.where(
            or_(
                Ticket.title.ilike(f"%{search}%"),
                Ticket.description.ilike(f"%{search}%"),
                Ticket.ticket_number.ilike(f"%{search}%"),
            )
        )
    if my_tickets:
        query = query.where(
            or_(
                Ticket.assignee_id == current_user.id,
                Ticket.creator_id == current_user.id,
            )
        )

    # Site restriction for non-admins
    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.where(Ticket.site_id == current_user.site_id)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(Ticket.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    tickets = result.scalars().all()

    return {"items": tickets, "total": total, "page": page, "page_size": page_size}


@router.get("/{ticket_id}", response_model=dict)
async def get_ticket(
    ticket_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get ticket details with comments"""
    result = await db.execute(
        select(Ticket)
        .options(
            selectinload(Ticket.category),
            selectinload(Ticket.assignee),
            selectinload(Ticket.creator),
            selectinload(Ticket.computer),
            selectinload(Ticket.comments).selectinload(TicketComment.author),
            selectinload(Ticket.attachments),
        )
        .where(Ticket.id == ticket_id)
    )
    ticket = result.scalar_one_or_none()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    # Access check
    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN]:
        if ticket.assignee_id != current_user.id and ticket.creator_id != current_user.id:
            if current_user.site_id and ticket.site_id != current_user.site_id:
                raise HTTPException(status_code=403, detail="Access denied")

    return ticket


@router.post("", response_model=dict, status_code=201)
async def create_ticket(
    data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new ticket"""
    # Generate ticket number
    today = datetime.utcnow().strftime("%Y%m%d")
    count_result = await db.execute(
        select(func.count(Ticket.id)).where(Ticket.ticket_number.like(f"TKT-{today}%"))
    )
    count = count_result.scalar() + 1
    ticket_number = f"TKT-{today}-{count:04d}"

    ticket = Ticket(
        **data,
        ticket_number=ticket_number,
        creator_id=current_user.id,
        site_id=current_user.site_id,
    )
    db.add(ticket)
    await db.commit()
    await db.refresh(ticket)

    return {"ticket": ticket, "message": "Ticket created successfully"}


@router.put("/{ticket_id}", response_model=dict)
async def update_ticket(
    ticket_id: str,
    data: dict,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Update ticket"""
    result = await db.execute(select(Ticket).where(Ticket.id == ticket_id))
    ticket = result.scalar_one_or_none()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    # Permission check
    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN]:
        if ticket.assignee_id != current_user.id and ticket.creator_id != current_user.id:
            raise HTTPException(status_code=403, detail="Not authorized to update this ticket")

    old_status = ticket.status
    for key, value in data.items():
        if hasattr(ticket, key):
            setattr(ticket, key, value)

    # Set timestamps
    if "status" in data and data["status"] != old_status:
        if data["status"] == TicketStatus.RESOLVED and old_status != TicketStatus.RESOLVED:
            ticket.resolved_at = datetime.utcnow()
        elif data["status"] == TicketStatus.CLOSED and old_status != TicketStatus.CLOSED:
            ticket.closed_at = datetime.utcnow()

    if "assignee_id" in data and data["assignee_id"] and not ticket.first_response_at:
        ticket.first_response_at = datetime.utcnow()

    await db.commit()
    await db.refresh(ticket)
    return {"ticket": ticket, "message": "Ticket updated"}


@router.post("/{ticket_id}/comments", response_model=dict)
async def add_ticket_comment(
    ticket_id: str,
    content: str,
    is_internal: bool = False,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Add comment to ticket"""
    result = await db.execute(select(Ticket).where(Ticket.id == ticket_id))
    ticket = result.scalar_one_or_none()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    comment = TicketComment(
        ticket_id=ticket_id,
        author_id=current_user.id,
        content=content,
        is_internal=is_internal,
    )
    db.add(comment)

    # Update ticket status if needed
    if ticket.status == TicketStatus.OPEN:
        ticket.status = TicketStatus.IN_PROGRESS
        if not ticket.first_response_at:
            ticket.first_response_at = datetime.utcnow()

    await db.commit()
    await db.refresh(comment)
    return {"comment": comment, "message": "Comment added"}


@router.post("/{ticket_id}/assign", response_model=dict)
async def assign_ticket(
    ticket_id: str,
    assignee_id: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Assign ticket to technician"""
    result = await db.execute(select(Ticket).where(Ticket.id == ticket_id))
    ticket = result.scalar_one_or_none()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    # Verify assignee exists
    assignee_result = await db.execute(select(User).where(User.id == assignee_id))
    if not assignee_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Assignee not found")

    ticket.assignee_id = assignee_id
    if ticket.status == TicketStatus.OPEN:
        ticket.status = TicketStatus.IN_PROGRESS
    if not ticket.first_response_at:
        ticket.first_response_at = datetime.utcnow()

    await db.commit()
    return {"message": "Ticket assigned", "ticket": ticket}


@router.get("/stats/summary", response_model=dict)
async def get_ticket_stats(
    site_id: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get ticket statistics for dashboard"""
    query = select(
        Ticket.status,
        func.count(Ticket.id),
    ).group_by(Ticket.status)

    if site_id:
        query = query.where(Ticket.site_id == site_id)
    elif current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.where(Ticket.site_id == current_user.site_id)

    result = await db.execute(query)
    rows = result.all()

    stats = {s.value: 0 for s in TicketStatus}
    for status, count in rows:
        stats[status.value] = count

    # Priority breakdown
    pri_query = select(
        Ticket.priority,
        func.count(Ticket.id),
    ).group_by(Ticket.priority)

    if site_id:
        pri_query = pri_query.where(Ticket.site_id == site_id)
    elif current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        pri_query = pri_query.where(Ticket.site_id == current_user.site_id)

    pri_result = await db.execute(pri_query)
    pri_rows = pri_result.all()

    priority_stats = {p.value: 0 for p in TicketPriority}
    for priority, count in pri_rows:
        priority_stats[priority.value] = count

    # SLA breaches
    sla_breaches = await db.scalar(
        select(func.count(Ticket.id)).where(
            Ticket.sla_breach_at.isnot(None),
            Ticket.sla_breach_at < datetime.utcnow(),
            Ticket.status.in_([TicketStatus.OPEN, TicketStatus.IN_PROGRESS, TicketStatus.PENDING_USER]),
        )
    )

    return {
        "by_status": stats,
        "by_priority": priority_stats,
        "sla_breaches": sla_breaches,
        "total": sum(stats.values()),
    }


# ==================== Categories ====================

@categories_router.get("", response_model=dict)
async def list_categories(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List ticket categories"""
    result = await db.execute(
        select(TicketCategory).where(TicketCategory.is_active == True).order_by(TicketCategory.name)
    )
    categories = result.scalars().all()
    return {"items": categories}


@categories_router.post("", response_model=dict, status_code=201)
async def create_category(
    data: dict,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Create ticket category"""
    category = TicketCategory(**data)
    db.add(category)
    await db.commit()
    await db.refresh(category)
    return {"category": category, "message": "Category created"}


# ==================== SLA Config ====================

@sla_router.get("", response_model=dict)
async def list_sla_configs(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List SLA configurations"""
    result = await db.execute(select(SLAConfig).where(SLAConfig.is_active == True).order_by(SLAConfig.priority))
    configs = result.scalars().all()
    return {"items": configs}


@sla_router.post("", response_model=dict, status_code=201)
async def create_sla_config(
    data: dict,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Create SLA configuration"""
    config = SLAConfig(**data)
    db.add(config)
    await db.commit()
    await db.refresh(config)
    return {"config": config, "message": "SLA config created"}


# ==================== Knowledge Base ====================

@kb_router.get("", response_model=dict)
async def list_kb_articles(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    category_id: Optional[str] = None,
    search: Optional[str] = None,
    published_only: bool = True,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List knowledge base articles"""
    query = select(KnowledgeBase).options(selectinload(KnowledgeBase.category), selectinload(KnowledgeBase.author))

    if published_only:
        query = query.where(KnowledgeBase.is_published == True)
    if category_id:
        query = query.where(KnowledgeBase.category_id == category_id)
    if search:
        query = query.where(
            or_(
                KnowledgeBase.title.ilike(f"%{search}%"),
                KnowledgeBase.content.ilike(f"%{search}%"),
            )
        )

    # Internal articles only for staff
    if current_user.role == UserRole.VIEWER:
        query = query.where(KnowledgeBase.is_internal == False)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(KnowledgeBase.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    articles = result.scalars().all()

    return {"items": articles, "total": total, "page": page, "page_size": page_size}


@kb_router.post("", response_model=dict, status_code=201)
async def create_kb_article(
    data: dict,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Create KB article"""
    article = KnowledgeBase(**data, author_id=current_user.id)
    db.add(article)
    await db.commit()
    await db.refresh(article)
    return {"article": article, "message": "Article created"}