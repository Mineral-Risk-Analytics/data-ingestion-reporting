"""Analyst notes.

Schema cleanup 2026-12-07 (migration 068): the report-generation tables
(``report_templates``, ``report_template_focus_entities``, ``report_runs``,
``report_insights``) were dropped. They belonged to an abandoned reporting
module — no code referenced them and no row was ever written. Editorial
content lives in ``insight_posts`` (app/models/intelligence.py).
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class AnalystNote(Base):
    """
    Free-text analyst annotation on any entity. entity_id is a string to support
    both UUID (companies) and integer (materials, regulations) PKs without a
    polymorphic FK setup.
    """

    __tablename__ = "analyst_notes"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    # company | company_material_exposure | company_supply_relationship |
    # company_regulation_exposure | company_vehicle_model | material | ...
    entity_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    note_type: Mapped[str] = mapped_column(String(64), nullable=False)
    note_text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
