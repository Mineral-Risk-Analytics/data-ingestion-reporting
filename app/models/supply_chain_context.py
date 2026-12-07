"""Canonical activity-stage reference table.

Schema cleanup 2026-12-07 (migration 068) removed three tables that used
to live in this module:

  * ``supply_chain_contexts`` — per-domain config (pillar weights, HS
    prefixes). Empty; its only reader was a legacy fallback in the
    Comtrade ingester that could never succeed with the table empty.
  * ``company_activity_stages`` — companies x stages join. Never written;
    ``Company.primary_activity_stage_fk`` carries the stage today.
  * ``company_jv_parents`` — multi-parent JV edges. Never written;
    ``Company.parent_company_id`` covers the single-parent case.

What remains is ``SupplyChainStage`` (migration 044), the normalised
activity-stage vocabulary that ``Company`` FKs into.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Optional

from sqlalchemy import DateTime, Integer, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class SupplyChainStage(Base):
    """Canonical ACTIVITY-stage taxonomy (Axis B, migration 044).

    The codebase carries TWO orthogonal "stage" axes:

      * Axis A — product form (ore | concentrate | intermediate | refined
        | battery_grade | fabricated | scrap).  Lives on
        ``hs_code_material_mappings.supply_chain_stage`` and
        ``facilities.supply_chain_stage``.  NOT this table.

      * Axis B — activity (mining | refining | cell_making | …).  THIS
        TABLE.

    ``typical_output_forms`` captures the many-to-many relationship from
    this table's stage_code to Axis A product forms — advisory only, used
    by partner-curation UI for cross-checks.

    Referenced by ``Company.primary_activity_stage_fk`` and (deferred
    migration) ``CompanyMaterialExposure.supply_chain_stage_fk``.  Seeded by
    ``app.services.ingestion.seed_supply_chain_stages``.
    """

    __tablename__ = "supply_chain_stages"

    stage_code: Mapped[str] = mapped_column(String(64), primary_key=True)
    display_name: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    typical_facility_types: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)
    typical_output_forms: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)
    bottleneck_weight: Mapped[Decimal] = mapped_column(
        Numeric(precision=4, scale=2), nullable=False, server_default="1.0"
    )
    hs_chapter_hint: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
