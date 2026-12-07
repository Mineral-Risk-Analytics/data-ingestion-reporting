"""Platform users.

Schema cleanup 2026-12-07 (migration 068): the multi-tenant scaffolding
(``tenants``, ``usage_events``, ``users.tenant_id``) was dropped. It was
created in the baseline for a SaaS transition that never happened — no
code path ever wrote to it and every table was empty. ``users`` is kept
but no longer carries a tenant foreign key. It is also empty and nothing
imports this model today (Clerk is the system of record for identity);
whether to keep it is an open cleanup question, not decided here.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class User(Base):
    """Platform user synced from Clerk."""

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    clerk_user_id: Mapped[str] = mapped_column(
        String(128), unique=True, nullable=False, index=True
    )
    email: Mapped[str] = mapped_column(String(512), nullable=False, index=True)
    role: Mapped[str] = mapped_column(String(64), nullable=False, default="member")
    # owner | admin | analyst | member
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
