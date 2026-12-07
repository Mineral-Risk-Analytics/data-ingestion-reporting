"""Schema cleanup batch — drop tables left behind by earlier pivots.

Revision ID: 068
Revises: 067

Decided 2026-12-07 with Nicole after a schema audit (reference counts in
code + live row counts; see claude/data_roadmap.md §0). Drops eleven
tables and two columns that no live code path uses:

  Abandoned reporting module (never referenced, never written):
    report_templates, report_template_focus_entities, report_runs,
    report_insights
  Abandoned multi-tenant scaffolding (never referenced, never written):
    tenants, usage_events, the users.tenant_id column, and the
    ingestion_runs.org_id column (a nullable tenant link from the
    baseline that the ORM model never declared)
  Never-written join tables:
    company_activity_stages, company_jv_parents
  Seed staleness review (tool removed in the same change):
    seed_review_runs, seed_review_findings
  Legacy domain config:
    supply_chain_contexts — its only reader was a fallback branch in the
    Comtrade ingester, removed in the same change.

Safety: upgrade() refuses to run if any of these tables holds rows, with
one exception. ``supply_chain_contexts`` is exempt because migration 001
seeds one static ``ev_battery`` config row into it, so a database built
fresh from the migration chain legitimately has that row; it is
configuration, not collected data.

downgrade() recreates every table, index, and constraint exactly as they
stood at revision 067 (DDL captured from a database migrated to 067), and
re-seeds the ``ev_battery`` row. The two columns come back as the last column of
their table rather than in their original position, and
``users.tenant_id`` can only be re-added while ``users`` is empty (it is
NOT NULL with no default, as before).
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "068"
down_revision = "067"
branch_labels = None
depends_on = None


# Children before parents.  The two tenant-link columns on kept tables
# (users.tenant_id, ingestion_runs.org_id) are dropped between
# usage_events and tenants (see upgrade()).
_DROP_BEFORE_USERS_COLUMN = (
    "report_insights",
    "report_runs",
    "report_template_focus_entities",
    "report_templates",
    "usage_events",
)
_DROP_AFTER_USERS_COLUMN = (
    "tenants",
    "company_activity_stages",
    "company_jv_parents",
    "supply_chain_contexts",
    "seed_review_findings",
    "seed_review_runs",
)

# supply_chain_contexts is deliberately absent: see module docstring.
_MUST_BE_EMPTY = (
    "report_insights",
    "report_runs",
    "report_template_focus_entities",
    "report_templates",
    "usage_events",
    "tenants",
    "company_activity_stages",
    "company_jv_parents",
    "seed_review_findings",
    "seed_review_runs",
)


def upgrade() -> None:
    bind = op.get_bind()
    populated = [
        table
        for table in _MUST_BE_EMPTY
        if bind.execute(sa.text(f"SELECT EXISTS (SELECT 1 FROM {table})")).scalar()
    ]
    if populated:
        raise RuntimeError(
            "Migration 068 drops tables that were expected to be empty, but "
            f"these hold rows: {', '.join(populated)}. Nothing was dropped. "
            "Inspect the data before re-running."
        )

    for table in _DROP_BEFORE_USERS_COLUMN:
        op.drop_table(table)

    # Dropping each column also drops its foreign key to tenants
    # (users_tenant_id_fkey, ingestion_runs_org_id_fkey).
    op.drop_index("ix_users_tenant_id", table_name="users")
    op.drop_column("users", "tenant_id")
    op.drop_column("ingestion_runs", "org_id")

    for table in _DROP_AFTER_USERS_COLUMN:
        op.drop_table(table)


_RECREATE_SQL = (
    """\
CREATE TABLE company_activity_stages (
    company_id uuid NOT NULL,
    stage_code character varying(64) NOT NULL,
    is_primary boolean DEFAULT false NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
)""",
    """\
COMMENT ON COLUMN company_activity_stages.is_primary IS 'Convenience flag: TRUE for the company''s primary activity stage (matches companies.primary_activity_stage_fk).  Lets scoring queries join through one table instead of two.'""",
    """\
CREATE TABLE company_jv_parents (
    jv_vehicle_id uuid NOT NULL,
    parent_id uuid NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT ck_jv_parent_not_self CHECK ((jv_vehicle_id <> parent_id))
)""",
    """\
COMMENT ON COLUMN company_jv_parents.jv_vehicle_id IS 'The JV-vehicle Company (ownership_type=''jv_vehicle'').'""",
    """\
COMMENT ON COLUMN company_jv_parents.parent_id IS 'A parent of the JV vehicle.  TLEA has two rows here — one per parent (Tianqi, IGO).  Talison Lithium has three (Tianqi via TLEA, Albemarle, IGO via TLEA).'""",
    """\
CREATE TABLE report_insights (
    id integer NOT NULL,
    report_run_id integer NOT NULL,
    insight_type character varying(64) NOT NULL,
    title character varying(512) NOT NULL,
    body text NOT NULL,
    related_company_id uuid,
    related_material_id integer,
    related_regulation_id integer,
    related_geography_code character varying(2),
    sort_order integer DEFAULT 0 NOT NULL,
    metadata_json jsonb,
    created_at timestamp with time zone DEFAULT now()
)""",
    """\
CREATE SEQUENCE report_insights_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1""",
    """\
ALTER SEQUENCE report_insights_id_seq OWNED BY report_insights.id""",
    """\
CREATE TABLE report_runs (
    id integer NOT NULL,
    org_id uuid,
    template_id uuid,
    report_type character varying(64) NOT NULL,
    audience_type character varying(64) NOT NULL,
    as_of_date date NOT NULL,
    status character varying(32) DEFAULT 'queued'::character varying NOT NULL,
    parameters_json jsonb,
    created_at timestamp with time zone DEFAULT now(),
    completed_at timestamp with time zone
)""",
    """\
CREATE SEQUENCE report_runs_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1""",
    """\
ALTER SEQUENCE report_runs_id_seq OWNED BY report_runs.id""",
    """\
CREATE TABLE report_template_focus_entities (
    id integer NOT NULL,
    template_id uuid NOT NULL,
    entity_type character varying(64) NOT NULL,
    entity_id character varying(128) NOT NULL,
    created_at timestamp with time zone DEFAULT now()
)""",
    """\
CREATE SEQUENCE report_template_focus_entities_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1""",
    """\
ALTER SEQUENCE report_template_focus_entities_id_seq OWNED BY report_template_focus_entities.id""",
    """\
CREATE TABLE report_templates (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    org_id uuid,
    name character varying(255) NOT NULL,
    focus_type character varying(64) NOT NULL,
    audience_type character varying(64) NOT NULL,
    is_platform_template boolean DEFAULT false NOT NULL,
    weight_overrides jsonb,
    sections_config jsonb,
    created_at timestamp with time zone DEFAULT now(),
    updated_at timestamp with time zone DEFAULT now()
)""",
    """\
CREATE TABLE seed_review_findings (
    id integer NOT NULL,
    run_id uuid NOT NULL,
    seed_type character varying(64) NOT NULL,
    seed_key character varying(512) NOT NULL,
    seed_display_name text,
    seed_identifier_json jsonb NOT NULL,
    evidence_type character varying(64) NOT NULL,
    source_document_id integer,
    risk_event_id integer,
    evidence_json jsonb NOT NULL,
    relevance character varying(16) NOT NULL,
    match_signals_json jsonb NOT NULL,
    status character varying(32) DEFAULT 'open'::character varying NOT NULL,
    reviewed_at timestamp with time zone,
    reviewed_by character varying(256),
    reviewer_note text,
    created_at timestamp with time zone DEFAULT now() NOT NULL
)""",
    """\
CREATE SEQUENCE seed_review_findings_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1""",
    """\
ALTER SEQUENCE seed_review_findings_id_seq OWNED BY seed_review_findings.id""",
    """\
CREATE TABLE seed_review_runs (
    id integer NOT NULL,
    run_id uuid DEFAULT gen_random_uuid() NOT NULL,
    seed_types jsonb NOT NULL,
    since_date date,
    started_at timestamp with time zone DEFAULT now() NOT NULL,
    completed_at timestamp with time zone,
    total_seeds_checked integer DEFAULT 0 NOT NULL,
    total_findings integer DEFAULT 0 NOT NULL,
    parameters_json jsonb
)""",
    """\
CREATE SEQUENCE seed_review_runs_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1""",
    """\
ALTER SEQUENCE seed_review_runs_id_seq OWNED BY seed_review_runs.id""",
    """\
CREATE TABLE supply_chain_contexts (
    id integer NOT NULL,
    slug character varying(64) NOT NULL,
    name character varying(255) NOT NULL,
    description text,
    default_pillar_weights jsonb NOT NULL,
    high_concentration_geos jsonb NOT NULL,
    relevant_hs_code_prefixes jsonb NOT NULL,
    supply_chain_stages jsonb NOT NULL,
    is_active boolean DEFAULT true NOT NULL,
    created_at timestamp with time zone DEFAULT now(),
    updated_at timestamp with time zone DEFAULT now()
)""",
    """\
CREATE SEQUENCE supply_chain_contexts_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1""",
    """\
ALTER SEQUENCE supply_chain_contexts_id_seq OWNED BY supply_chain_contexts.id""",
    """\
CREATE TABLE tenants (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    clerk_org_id character varying(128) NOT NULL,
    name character varying(512) NOT NULL,
    plan character varying(64) DEFAULT 'starter'::character varying NOT NULL,
    metadata_json jsonb,
    created_at timestamp with time zone DEFAULT now(),
    updated_at timestamp with time zone DEFAULT now()
)""",
    """\
CREATE TABLE usage_events (
    id integer NOT NULL,
    tenant_id uuid NOT NULL,
    user_id uuid,
    event_type character varying(128) NOT NULL,
    metadata_json jsonb,
    created_at timestamp with time zone DEFAULT now()
)""",
    """\
CREATE SEQUENCE usage_events_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1""",
    """\
ALTER SEQUENCE usage_events_id_seq OWNED BY usage_events.id""",
    """\
ALTER TABLE ONLY report_insights ALTER COLUMN id SET DEFAULT nextval('report_insights_id_seq'::regclass)""",
    """\
ALTER TABLE ONLY report_runs ALTER COLUMN id SET DEFAULT nextval('report_runs_id_seq'::regclass)""",
    """\
ALTER TABLE ONLY report_template_focus_entities ALTER COLUMN id SET DEFAULT nextval('report_template_focus_entities_id_seq'::regclass)""",
    """\
ALTER TABLE ONLY seed_review_findings ALTER COLUMN id SET DEFAULT nextval('seed_review_findings_id_seq'::regclass)""",
    """\
ALTER TABLE ONLY seed_review_runs ALTER COLUMN id SET DEFAULT nextval('seed_review_runs_id_seq'::regclass)""",
    """\
ALTER TABLE ONLY supply_chain_contexts ALTER COLUMN id SET DEFAULT nextval('supply_chain_contexts_id_seq'::regclass)""",
    """\
ALTER TABLE ONLY usage_events ALTER COLUMN id SET DEFAULT nextval('usage_events_id_seq'::regclass)""",
    """\
ALTER TABLE ONLY company_activity_stages
    ADD CONSTRAINT pk_company_activity_stages PRIMARY KEY (company_id, stage_code)""",
    """\
ALTER TABLE ONLY company_jv_parents
    ADD CONSTRAINT pk_company_jv_parents PRIMARY KEY (jv_vehicle_id, parent_id)""",
    """\
ALTER TABLE ONLY report_insights
    ADD CONSTRAINT report_insights_pkey PRIMARY KEY (id)""",
    """\
ALTER TABLE ONLY report_runs
    ADD CONSTRAINT report_runs_pkey PRIMARY KEY (id)""",
    """\
ALTER TABLE ONLY report_template_focus_entities
    ADD CONSTRAINT report_template_focus_entities_pkey PRIMARY KEY (id)""",
    """\
ALTER TABLE ONLY report_templates
    ADD CONSTRAINT report_templates_pkey PRIMARY KEY (id)""",
    """\
ALTER TABLE ONLY seed_review_findings
    ADD CONSTRAINT seed_review_findings_pkey PRIMARY KEY (id)""",
    """\
ALTER TABLE ONLY seed_review_runs
    ADD CONSTRAINT seed_review_runs_pkey PRIMARY KEY (id)""",
    """\
ALTER TABLE ONLY supply_chain_contexts
    ADD CONSTRAINT supply_chain_contexts_pkey PRIMARY KEY (id)""",
    """\
ALTER TABLE ONLY supply_chain_contexts
    ADD CONSTRAINT supply_chain_contexts_slug_key UNIQUE (slug)""",
    """\
ALTER TABLE ONLY tenants
    ADD CONSTRAINT tenants_clerk_org_id_key UNIQUE (clerk_org_id)""",
    """\
ALTER TABLE ONLY tenants
    ADD CONSTRAINT tenants_pkey PRIMARY KEY (id)""",
    """\
ALTER TABLE ONLY seed_review_runs
    ADD CONSTRAINT uq_seed_review_run_id UNIQUE (run_id)""",
    """\
ALTER TABLE ONLY usage_events
    ADD CONSTRAINT usage_events_pkey PRIMARY KEY (id)""",
    """\
CREATE INDEX ix_company_activity_stages_stage ON company_activity_stages USING btree (stage_code)""",
    """\
CREATE INDEX ix_company_jv_parents_parent ON company_jv_parents USING btree (parent_id)""",
    """\
CREATE INDEX ix_report_insights_report_run_id ON report_insights USING btree (report_run_id)""",
    """\
CREATE INDEX ix_report_runs_org_id ON report_runs USING btree (org_id)""",
    """\
CREATE INDEX ix_report_runs_report_type ON report_runs USING btree (report_type)""",
    """\
CREATE INDEX ix_report_template_focus_entities_template_id ON report_template_focus_entities USING btree (template_id)""",
    """\
CREATE INDEX ix_report_templates_focus_type ON report_templates USING btree (focus_type)""",
    """\
CREATE INDEX ix_report_templates_org_id ON report_templates USING btree (org_id)""",
    """\
CREATE INDEX ix_seed_review_findings_ident ON seed_review_findings USING gin (seed_identifier_json)""",
    """\
CREATE INDEX ix_seed_review_findings_run_id ON seed_review_findings USING btree (run_id)""",
    """\
CREATE INDEX ix_seed_review_findings_seed ON seed_review_findings USING btree (seed_type, seed_key)""",
    """\
CREATE INDEX ix_seed_review_findings_status ON seed_review_findings USING btree (status)""",
    """\
CREATE UNIQUE INDEX ix_supply_chain_contexts_slug ON supply_chain_contexts USING btree (slug)""",
    """\
CREATE UNIQUE INDEX ix_tenants_clerk_org_id ON tenants USING btree (clerk_org_id)""",
    """\
CREATE INDEX ix_usage_events_event_type ON usage_events USING btree (event_type)""",
    """\
CREATE INDEX ix_usage_events_tenant_id ON usage_events USING btree (tenant_id)""",
    """\
ALTER TABLE ONLY company_activity_stages
    ADD CONSTRAINT company_activity_stages_company_id_fkey FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE""",
    """\
ALTER TABLE ONLY company_activity_stages
    ADD CONSTRAINT company_activity_stages_stage_code_fkey FOREIGN KEY (stage_code) REFERENCES supply_chain_stages(stage_code) ON DELETE RESTRICT""",
    """\
ALTER TABLE ONLY company_jv_parents
    ADD CONSTRAINT company_jv_parents_jv_vehicle_id_fkey FOREIGN KEY (jv_vehicle_id) REFERENCES companies(id) ON DELETE CASCADE""",
    """\
ALTER TABLE ONLY company_jv_parents
    ADD CONSTRAINT company_jv_parents_parent_id_fkey FOREIGN KEY (parent_id) REFERENCES companies(id) ON DELETE CASCADE""",
    """\
ALTER TABLE ONLY report_insights
    ADD CONSTRAINT report_insights_related_company_id_fkey FOREIGN KEY (related_company_id) REFERENCES companies(id) ON DELETE SET NULL""",
    """\
ALTER TABLE ONLY report_insights
    ADD CONSTRAINT report_insights_related_material_id_fkey FOREIGN KEY (related_material_id) REFERENCES materials(id) ON DELETE SET NULL""",
    """\
ALTER TABLE ONLY report_insights
    ADD CONSTRAINT report_insights_related_regulation_id_fkey FOREIGN KEY (related_regulation_id) REFERENCES regulations(id) ON DELETE SET NULL""",
    """\
ALTER TABLE ONLY report_insights
    ADD CONSTRAINT report_insights_report_run_id_fkey FOREIGN KEY (report_run_id) REFERENCES report_runs(id) ON DELETE CASCADE""",
    """\
ALTER TABLE ONLY report_runs
    ADD CONSTRAINT report_runs_org_id_fkey FOREIGN KEY (org_id) REFERENCES tenants(id) ON DELETE SET NULL""",
    """\
ALTER TABLE ONLY report_runs
    ADD CONSTRAINT report_runs_template_id_fkey FOREIGN KEY (template_id) REFERENCES report_templates(id) ON DELETE SET NULL""",
    """\
ALTER TABLE ONLY report_template_focus_entities
    ADD CONSTRAINT report_template_focus_entities_template_id_fkey FOREIGN KEY (template_id) REFERENCES report_templates(id) ON DELETE CASCADE""",
    """\
ALTER TABLE ONLY report_templates
    ADD CONSTRAINT report_templates_org_id_fkey FOREIGN KEY (org_id) REFERENCES tenants(id) ON DELETE CASCADE""",
    """\
ALTER TABLE ONLY seed_review_findings
    ADD CONSTRAINT seed_review_findings_risk_event_id_fkey FOREIGN KEY (risk_event_id) REFERENCES risk_events(id) ON DELETE SET NULL""",
    """\
ALTER TABLE ONLY seed_review_findings
    ADD CONSTRAINT seed_review_findings_run_id_fkey FOREIGN KEY (run_id) REFERENCES seed_review_runs(run_id) ON DELETE CASCADE""",
    """\
ALTER TABLE ONLY seed_review_findings
    ADD CONSTRAINT seed_review_findings_source_document_id_fkey FOREIGN KEY (source_document_id) REFERENCES source_documents(id) ON DELETE CASCADE""",
    """\
ALTER TABLE ONLY usage_events
    ADD CONSTRAINT usage_events_tenant_id_fkey FOREIGN KEY (tenant_id) REFERENCES tenants(id) ON DELETE CASCADE""",
    """\
ALTER TABLE ONLY usage_events
    ADD CONSTRAINT usage_events_user_id_fkey FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL""",
)

_RESEED_SUPPLY_CHAIN_CONTEXT = """
INSERT INTO supply_chain_contexts
    (slug, name, description, default_pillar_weights,
     high_concentration_geos, relevant_hs_code_prefixes,
     supply_chain_stages, is_active)
VALUES (
    'ev_battery',
    'EV Battery Supply Chain',
    'Lithium-ion battery supply chain covering critical minerals '
    '(lithium, cobalt, graphite, nickel, manganese), cell '
    'manufacturing, and pack assembly for electric vehicles.',
    '{"material_concentration": 0.30, "geopolitical_trade": 0.20, "regulatory": 0.20, "operational": 0.15, "financial": 0.15}'::jsonb,
    '["CN", "CD", "RU"]'::jsonb,
    '["8507", "2825", "2836", "2604", "2602", "2501"]'::jsonb,
    '["miner", "refiner", "cell_maker", "pack_maker", "oem", "trader"]'::jsonb,
    true
)
"""


def downgrade() -> None:
    # usage_events carries an FK to users, which already exists; every
    # other FK target is either recreated here or a table 068 never touched.
    for statement in _RECREATE_SQL:
        op.execute(sa.text(statement))

    op.add_column(
        "users",
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
    )
    op.create_index("ix_users_tenant_id", "users", ["tenant_id"])
    op.create_foreign_key(
        "users_tenant_id_fkey",
        "users",
        "tenants",
        ["tenant_id"],
        ["id"],
        ondelete="CASCADE",
    )

    op.add_column(
        "ingestion_runs",
        sa.Column("org_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        "ingestion_runs_org_id_fkey",
        "ingestion_runs",
        "tenants",
        ["org_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.execute(sa.text(_RESEED_SUPPLY_CHAIN_CONTEXT))
