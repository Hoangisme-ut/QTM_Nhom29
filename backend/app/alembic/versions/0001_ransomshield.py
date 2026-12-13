"""Initial RansomShield schema."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import CIDR, INET

revision = "0001_ransomshield"
down_revision = None
branch_labels = None
depends_on = None


def record_columns():
    return (
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )


def upgrade() -> None:
    op.create_table(
        "roles",
        *record_columns(),
        sa.Column("code", sa.Text(), unique=True, nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.CheckConstraint("btrim(code) <> ''", name="ck_roles_code_present"),
    )

    op.create_table(
        "users",
        *record_columns(),
        sa.Column("username", sa.Text(), unique=True, nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column(
            "role_id", sa.BigInteger(), sa.ForeignKey("roles.id"), nullable=False
        ),
        sa.Column(
            "is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False
        ),
    )
    op.create_index("ix_users_role_id", "users", ["role_id"])

    op.create_table(
        "network_zones",
        *record_columns(),
        sa.Column("code", sa.Text(), unique=True, nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("vlan_id", sa.SmallInteger(), unique=True, nullable=False),
        sa.Column("subnet", CIDR(), unique=True, nullable=False),
        sa.CheckConstraint("btrim(code) <> ''", name="ck_network_zones_code_present"),
        sa.CheckConstraint(
            "vlan_id BETWEEN 1 AND 4094", name="ck_network_zones_vlan_range"
        ),
    )

    op.create_table(
        "devices",
        *record_columns(),
        sa.Column("code", sa.Text(), unique=True, nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column(
            "zone_id",
            sa.BigInteger(),
            sa.ForeignKey("network_zones.id"),
            nullable=False,
        ),
        sa.Column("ip_address", INET(), unique=True, nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.CheckConstraint("btrim(code) <> ''", name="ck_devices_code_present"),
        sa.CheckConstraint(
            "status IN ('ONLINE', 'OFFLINE', 'ISOLATED')", name="ck_devices_status"
        ),
    )
    op.create_index("ix_devices_zone_id", "devices", ["zone_id"])

    op.create_table(
        "network_links",
        *record_columns(),
        sa.Column(
            "source_device_id",
            sa.BigInteger(),
            sa.ForeignKey("devices.id"),
            nullable=False,
        ),
        sa.Column(
            "destination_device_id",
            sa.BigInteger(),
            sa.ForeignKey("devices.id"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "source_device_id <> destination_device_id",
            name="ck_network_links_distinct_devices",
        ),
        sa.UniqueConstraint(
            "source_device_id",
            "destination_device_id",
            name="uq_network_links_source_device_id_destination_device_id",
        ),
    )
    op.create_index(
        "ix_network_links_destination_device_id",
        "network_links",
        ["destination_device_id"],
    )

    op.create_table(
        "file_assets",
        *record_columns(),
        sa.Column("code", sa.Text(), unique=True, nullable=False),
        sa.Column(
            "device_id", sa.BigInteger(), sa.ForeignKey("devices.id"), nullable=False
        ),
        sa.Column("virtual_path", sa.Text(), nullable=False),
        sa.Column(
            "is_canary", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
        sa.Column("status", sa.Text(), nullable=False),
        sa.CheckConstraint("btrim(code) <> ''", name="ck_file_assets_code_present"),
        sa.CheckConstraint(
            "status IN ('AVAILABLE', 'UNAVAILABLE')", name="ck_file_assets_status"
        ),
        sa.UniqueConstraint(
            "device_id", "virtual_path", name="uq_file_assets_device_id_virtual_path"
        ),
    )

    op.create_table(
        "scenarios",
        *record_columns(),
        sa.Column("code", sa.Text(), unique=True, nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("purpose", sa.Text(), nullable=False),
        sa.Column("evaluation_label", sa.Text(), nullable=False),
        sa.CheckConstraint("btrim(code) <> ''", name="ck_scenarios_code_present"),
        sa.CheckConstraint(
            "evaluation_label IN ('NORMAL', 'ABNORMAL')",
            name="ck_scenarios_evaluation_label",
        ),
    )

    op.create_table(
        "simulation_runs",
        *record_columns(),
        sa.Column("code", sa.Text(), unique=True, nullable=False),
        sa.Column(
            "scenario_id",
            sa.BigInteger(),
            sa.ForeignKey("scenarios.id"),
            nullable=False,
        ),
        sa.Column("defense_level", sa.SmallInteger(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("seed", sa.BigInteger(), nullable=True),
        sa.CheckConstraint("btrim(code) <> ''", name="ck_simulation_runs_code_present"),
        sa.CheckConstraint(
            "defense_level BETWEEN 0 AND 3", name="ck_simulation_runs_defense_level"
        ),
        sa.CheckConstraint(
            "(status = 'RUNNING' AND ended_at IS NULL) OR (status IN ('STOPPED', 'COMPLETED') "
            "AND ended_at IS NOT NULL AND ended_at >= started_at)",
            name="ck_simulation_runs_lifecycle",
        ),
    )
    op.create_index(
        "ix_simulation_runs_scenario_id", "simulation_runs", ["scenario_id"]
    )

    op.create_table(
        "events",
        *record_columns(),
        sa.Column("code", sa.Text(), unique=True, nullable=False),
        sa.Column(
            "simulation_run_id",
            sa.BigInteger(),
            sa.ForeignKey("simulation_runs.id"),
            nullable=False,
        ),
        sa.Column(
            "device_id", sa.BigInteger(), sa.ForeignKey("devices.id"), nullable=False
        ),
        sa.Column("source_ip", INET(), nullable=False),
        sa.Column("event_type", sa.Text(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "file_asset_id",
            sa.BigInteger(),
            sa.ForeignKey("file_assets.id"),
            nullable=True,
        ),
        sa.Column(
            "zone_id",
            sa.BigInteger(),
            sa.ForeignKey("network_zones.id"),
            nullable=False,
        ),
        sa.Column(
            "is_simulated", sa.Boolean(), server_default=sa.text("true"), nullable=False
        ),
        sa.CheckConstraint("btrim(code) <> ''", name="ck_events_code_present"),
        sa.CheckConstraint(
            "btrim(event_type) <> ''", name="ck_events_event_type_present"
        ),
    )
    op.create_index(
        "ix_events_device_id_timestamp", "events", ["device_id", "timestamp"]
    )
    op.create_index(
        "ix_events_simulation_run_id_timestamp",
        "events",
        ["simulation_run_id", "timestamp"],
    )
    op.create_index("ix_events_file_asset_id", "events", ["file_asset_id"])
    op.create_index("ix_events_zone_id", "events", ["zone_id"])

    op.create_table(
        "incidents",
        *record_columns(),
        sa.Column("code", sa.Text(), unique=True, nullable=False),
        sa.Column(
            "simulation_run_id",
            sa.BigInteger(),
            sa.ForeignKey("simulation_runs.id"),
            nullable=False,
        ),
        sa.Column(
            "device_id", sa.BigInteger(), sa.ForeignKey("devices.id"), nullable=False
        ),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("risk_score", sa.SmallInteger(), nullable=False),
        sa.Column("severity", sa.Text(), nullable=False),
        sa.CheckConstraint("btrim(code) <> ''", name="ck_incidents_code_present"),
        sa.CheckConstraint(
            "status IN ('OPEN', 'RESOLVED')", name="ck_incidents_status"
        ),
        sa.CheckConstraint(
            "((risk_score BETWEEN 0 AND 29 AND severity = 'LOW') OR (risk_score BETWEEN 30 AND "
            "59 AND severity = 'MEDIUM') OR (risk_score BETWEEN 60 AND 79 AND severity = "
            "'HIGH') OR (risk_score BETWEEN 80 AND 100 AND severity = 'CRITICAL'))",
            name="ck_incidents_risk_severity",
        ),
    )
    op.create_index(
        "ix_incidents_simulation_run_id", "incidents", ["simulation_run_id"]
    )
    op.create_index("ix_incidents_device_id", "incidents", ["device_id"])

    op.create_table(
        "alerts",
        *record_columns(),
        sa.Column("code", sa.Text(), unique=True, nullable=False),
        sa.Column(
            "event_id", sa.BigInteger(), sa.ForeignKey("events.id"), nullable=False
        ),
        sa.Column(
            "incident_id", sa.BigInteger(), sa.ForeignKey("incidents.id"), nullable=True
        ),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("risk_score", sa.SmallInteger(), nullable=False),
        sa.Column("severity", sa.Text(), nullable=False),
        sa.CheckConstraint("btrim(code) <> ''", name="ck_alerts_code_present"),
        sa.CheckConstraint(
            "((risk_score BETWEEN 0 AND 29 AND severity = 'LOW') OR (risk_score BETWEEN 30 AND "
            "59 AND severity = 'MEDIUM') OR (risk_score BETWEEN 60 AND 79 AND severity = "
            "'HIGH') OR (risk_score BETWEEN 80 AND 100 AND severity = 'CRITICAL'))",
            name="ck_alerts_risk_severity",
        ),
    )
    op.create_index("ix_alerts_event_id", "alerts", ["event_id"])
    op.create_index("ix_alerts_incident_id", "alerts", ["incident_id"])

    op.create_table(
        "security_policies",
        *record_columns(),
        sa.Column("code", sa.Text(), unique=True, nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("defense_level", sa.SmallInteger(), nullable=False),
        sa.Column(
            "enabled", sa.Boolean(), server_default=sa.text("true"), nullable=False
        ),
        sa.CheckConstraint(
            "btrim(code) <> ''", name="ck_security_policies_code_present"
        ),
        sa.CheckConstraint(
            "defense_level BETWEEN 0 AND 3", name="ck_security_policies_defense_level"
        ),
    )

    op.create_table(
        "response_actions",
        *record_columns(),
        sa.Column("code", sa.Text(), unique=True, nullable=False),
        sa.Column(
            "incident_id", sa.BigInteger(), sa.ForeignKey("incidents.id"), nullable=True
        ),
        sa.Column(
            "policy_id",
            sa.BigInteger(),
            sa.ForeignKey("security_policies.id"),
            nullable=True,
        ),
        sa.Column(
            "device_id", sa.BigInteger(), sa.ForeignKey("devices.id"), nullable=False
        ),
        sa.Column("action_type", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.CheckConstraint(
            "btrim(code) <> ''", name="ck_response_actions_code_present"
        ),
        sa.CheckConstraint(
            "action_type IN ('ISOLATE', 'RELEASE', 'RESTORE')",
            name="ck_response_actions_action_type",
        ),
        sa.CheckConstraint(
            "status IN ('PENDING', 'COMPLETED', 'FAILED')",
            name="ck_response_actions_status",
        ),
    )
    op.create_index(
        "ix_response_actions_incident_id", "response_actions", ["incident_id"]
    )
    op.create_index("ix_response_actions_policy_id", "response_actions", ["policy_id"])
    op.create_index("ix_response_actions_device_id", "response_actions", ["device_id"])

    op.create_table(
        "backups",
        *record_columns(),
        sa.Column("code", sa.Text(), unique=True, nullable=False),
        sa.Column(
            "file_asset_id",
            sa.BigInteger(),
            sa.ForeignKey("file_assets.id"),
            nullable=False,
        ),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("sha256", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.CheckConstraint("btrim(code) <> ''", name="ck_backups_code_present"),
        sa.CheckConstraint("version > 0", name="ck_backups_positive_version"),
        sa.CheckConstraint("sha256 ~ '^[0-9a-f]{64}$'", name="ck_backups_sha256"),
        sa.CheckConstraint(
            "status IN ('AVAILABLE', 'RESTORED')", name="ck_backups_status"
        ),
        sa.UniqueConstraint(
            "file_asset_id", "version", name="uq_backups_file_asset_id_version"
        ),
    )

    op.create_table(
        "audit_logs",
        *record_columns(),
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("actor_type", sa.Text(), nullable=False),
        sa.Column("action", sa.Text(), nullable=False),
        sa.Column("target_code", sa.Text(), nullable=True),
        sa.CheckConstraint(
            "(actor_type = 'USER' AND user_id IS NOT NULL) OR (actor_type = 'SYSTEM' AND "
            "user_id IS NULL)",
            name="ck_audit_logs_actor",
        ),
        sa.CheckConstraint("btrim(action) <> ''", name="ck_audit_logs_action_present"),
    )
    op.create_index("ix_audit_logs_user_id", "audit_logs", ["user_id"])


def downgrade() -> None:
    op.drop_table("audit_logs")
    op.drop_table("backups")
    op.drop_table("response_actions")
    op.drop_table("security_policies")
    op.drop_table("alerts")
    op.drop_table("incidents")
    op.drop_table("events")
    op.drop_table("simulation_runs")
    op.drop_table("scenarios")
    op.drop_table("file_assets")
    op.drop_table("network_links")
    op.drop_table("devices")
    op.drop_table("network_zones")
    op.drop_table("users")
    op.drop_table("roles")
