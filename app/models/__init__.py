"""ORM models — import side effects register all metadata with Base."""

from app.models.battery_chemistry import BatteryChemistry, BatteryChemistryMaterial, ChemistryRiskScore
from app.models.country import Country, CountryGovernanceSignal
from app.models.criticality_signal import MaterialCriticalitySignal
from app.models.company import (
    Company,
    CompanyAlias,
    CompanyMaterialExposure,
    CompanyScore,
    CompanySupplyRelationship,
)
from app.models.documents import DocumentChunk, FilingBodySection, SourceDocument
from app.models.intelligence import InsightPost
from app.models.facility import CompanyFacility, Facility, FacilityMaterialLink
from app.models.ingestion import IngestionRun, RawApiPayload
from app.models.platform import User
from app.models.regulatory import (
    CompanyRegulationExposure,
    Regulation,
    RegulationGeographyScope,
    RegulationMaterialScope,
    RegulationSourceAlias,
    RiskEvent,
    RiskEventCompany,
    RiskEventFacility,
    RiskEventGeography,
    RiskEventHsMapping,
    RiskEventMaterial,
    RiskEventRegulation,
)
from app.models.reporting import AnalystNote
from app.models.scoring import (
    HsCodeGeographyRiskScore,
    MaterialGeographyRiskScore,
    MaterialGlobalRiskScore,
)
from app.models.source import Source
from app.models.supply_chain_context import SupplyChainStage
from app.models.supply import (
    CommodityPrice,
    HsCodeMaterialMapping,
    HsCodeProductionShare,
    Material,
    MaterialCapacityShare,
    MaterialProductionShare,
    TradeFlow,
)
from app.models.vehicle import CompanyVehicleModel, VehicleModelChemistry
from app.models.wmd import (  # noqa: F401
    WmdCommodity,
    WmdGroupProduction,
    WmdProduction,
)

__all__ = [
    # Battery chemistry
    "BatteryChemistry",
    "BatteryChemistryMaterial",
    "ChemistryRiskScore",
    # Country reference
    "Country",
    "CountryGovernanceSignal",
    "MaterialCriticalitySignal",
    # Company layer
    "Company",
    "CompanyAlias",
    "CompanyMaterialExposure",
    "CompanyScore",
    "CompanySupplyRelationship",
    # Documents
    "DocumentChunk",
    "FilingBodySection",
    "SourceDocument",
    # Intelligence hub
    "InsightPost",
    # Facility
    "CompanyFacility",
    "Facility",
    "FacilityMaterialLink",
    # Ingestion
    "IngestionRun",
    "RawApiPayload",
    # Platform
    "User",
    # Regulatory + events
    "CompanyRegulationExposure",
    "Regulation",
    "RegulationGeographyScope",
    "RegulationMaterialScope",
    "RegulationSourceAlias",
    "RiskEvent",
    "RiskEventCompany",
    "RiskEventFacility",
    "RiskEventGeography",
    "RiskEventHsMapping",
    "RiskEventMaterial",
    "RiskEventRegulation",
    # Reporting
    "AnalystNote",
    # Scoring
    "HsCodeGeographyRiskScore",
    "MaterialGeographyRiskScore",
    "MaterialGlobalRiskScore",
    # Source
    "Source",
    # Canonical activity-stage taxonomy (migration 044)
    "SupplyChainStage",
    # Supply
    "CommodityPrice",
    "HsCodeMaterialMapping",
    "HsCodeProductionShare",
    "Material",
    "MaterialCapacityShare",
    "MaterialProductionShare",
    "TradeFlow",
    # Vehicle (chemistry mix)
    "CompanyVehicleModel",
    "VehicleModelChemistry",
    # World Mining Data (migration 060) — cross-check layer, never feeds scoring
    "WmdCommodity",
    "WmdProduction",
    "WmdGroupProduction",
]
