from datetime import datetime
from ipaddress import IPv4Address, IPv4Network, IPv6Address, IPv6Network

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    SmallInteger,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import CIDR, INET
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Record(Base):
    __abstract__ = True

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Role(Record):
    __tablename__ = "roles"
    __table_args__ = (
        CheckConstraint("btrim(code) <> ''", name="ck_roles_code_present"),
    )

    code: Mapped[str] = mapped_column(Text, unique=True)
    name: Mapped[str] = mapped_column(Text)


class User(Record):
    __tablename__ = "users"
    __table_args__ = (Index("ix_users_role_id", "role_id"),)

    username: Mapped[str] = mapped_column(Text, unique=True)
    password_hash: Mapped[str] = mapped_column(Text)
    role_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("roles.id"))
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))


class NetworkZone(Record):
    __tablename__ = "network_zones"
    __table_args__ = (
        CheckConstraint("btrim(code) <> ''", name="ck_network_zones_code_present"),
        CheckConstraint(
            "vlan_id BETWEEN 1 AND 4094", name="ck_network_zones_vlan_range"
        ),
    )

    code: Mapped[str] = mapped_column(Text, unique=True)
    name: Mapped[str] = mapped_column(Text)
    vlan_id: Mapped[int] = mapped_column(SmallInteger, unique=True)
    subnet: Mapped[IPv4Network | IPv6Network] = mapped_column(CIDR, unique=True)


class Device(Record):
    __tablename__ = "devices"
    __table_args__ = (
        CheckConstraint("btrim(code) <> ''", name="ck_devices_code_present"),
        CheckConstraint(
            "status IN ('ONLINE', 'OFFLINE', 'ISOLATED')", name="ck_devices_status"
        ),
        Index("ix_devices_zone_id", "zone_id"),
    )

    code: Mapped[str] = mapped_column(Text, unique=True)
    name: Mapped[str] = mapped_column(Text)
    zone_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("network_zones.id"))
    ip_address: Mapped[IPv4Address | IPv6Address] = mapped_column(INET, unique=True)
    status: Mapped[str] = mapped_column(Text)


class NetworkLink(Record):
    __tablename__ = "network_links"
    __table_args__ = (
        CheckConstraint(
            "source_device_id <> destination_device_id",
            name="ck_network_links_distinct_devices",
        ),
        UniqueConstraint(
            "source_device_id",
            "destination_device_id",
            name="uq_network_links_source_device_id_destination_device_id",
        ),
        Index("ix_network_links_destination_device_id", "destination_device_id"),
    )

    source_device_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("devices.id"))
    destination_device_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("devices.id")
    )


class FileAsset(Record):
    __tablename__ = "file_assets"
    __table_args__ = (
        CheckConstraint("btrim(code) <> ''", name="ck_file_assets_code_present"),
        CheckConstraint(
            "status IN ('AVAILABLE', 'UNAVAILABLE')", name="ck_file_assets_status"
        ),
        UniqueConstraint(
            "device_id", "virtual_path", name="uq_file_assets_device_id_virtual_path"
        ),
    )

    code: Mapped[str] = mapped_column(Text, unique=True)
    device_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("devices.id"))
    virtual_path: Mapped[str] = mapped_column(Text)
    is_canary: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    status: Mapped[str] = mapped_column(Text)


class Scenario(Record):
    __tablename__ = "scenarios"
    __table_args__ = (
        CheckConstraint("btrim(code) <> ''", name="ck_scenarios_code_present"),
        CheckConstraint(
            "evaluation_label IN ('NORMAL', 'ABNORMAL')",
            name="ck_scenarios_evaluation_label",
        ),
    )

    code: Mapped[str] = mapped_column(Text, unique=True)
    name: Mapped[str] = mapped_column(Text)
    purpose: Mapped[str] = mapped_column(Text)
    evaluation_label: Mapped[str] = mapped_column(Text)


class SimulationRun(Record):
    __tablename__ = "simulation_runs"
    __table_args__ = (
        CheckConstraint("btrim(code) <> ''", name="ck_simulation_runs_code_present"),
        CheckConstraint(
            "defense_level BETWEEN 0 AND 3", name="ck_simulation_runs_defense_level"
        ),
        CheckConstraint(
            "(status = 'RUNNING' AND ended_at IS NULL) OR (status IN ('STOPPED', 'COMPLETED') "
            "AND ended_at IS NOT NULL AND ended_at >= started_at)",
            name="ck_simulation_runs_lifecycle",
        ),
        Index("ix_simulation_runs_scenario_id", "scenario_id"),
    )

    code: Mapped[str] = mapped_column(Text, unique=True)
    scenario_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("scenarios.id"))
    defense_level: Mapped[int] = mapped_column(SmallInteger)
    status: Mapped[str] = mapped_column(Text)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    seed: Mapped[int | None] = mapped_column(BigInteger)


class Event(Record):
    __tablename__ = "events"
    __table_args__ = (
        CheckConstraint("btrim(code) <> ''", name="ck_events_code_present"),
        CheckConstraint("btrim(event_type) <> ''", name="ck_events_event_type_present"),
        Index("ix_events_device_id_timestamp", "device_id", "timestamp"),
        Index(
            "ix_events_simulation_run_id_timestamp", "simulation_run_id", "timestamp"
        ),
        Index("ix_events_file_asset_id", "file_asset_id"),
        Index("ix_events_zone_id", "zone_id"),
    )

    code: Mapped[str] = mapped_column(Text, unique=True)
    simulation_run_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("simulation_runs.id")
    )
    device_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("devices.id"))
    source_ip: Mapped[IPv4Address | IPv6Address] = mapped_column(INET)
    event_type: Mapped[str] = mapped_column(Text)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    file_asset_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("file_assets.id")
    )
    zone_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("network_zones.id"))
    is_simulated: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))


class Incident(Record):
    __tablename__ = "incidents"
    __table_args__ = (
        CheckConstraint("btrim(code) <> ''", name="ck_incidents_code_present"),
        CheckConstraint("status IN ('OPEN', 'RESOLVED')", name="ck_incidents_status"),
        CheckConstraint(
            "((risk_score BETWEEN 0 AND 29 AND severity = 'LOW') OR (risk_score BETWEEN 30 AND "
            "59 AND severity = 'MEDIUM') OR (risk_score BETWEEN 60 AND 79 AND severity = "
            "'HIGH') OR (risk_score BETWEEN 80 AND 100 AND severity = 'CRITICAL'))",
            name="ck_incidents_risk_severity",
        ),
        Index("ix_incidents_simulation_run_id", "simulation_run_id"),
        Index("ix_incidents_device_id", "device_id"),
    )

    code: Mapped[str] = mapped_column(Text, unique=True)
    simulation_run_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("simulation_runs.id")
    )
    device_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("devices.id"))
    title: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text)
    risk_score: Mapped[int] = mapped_column(SmallInteger)
    severity: Mapped[str] = mapped_column(Text)


class Alert(Record):
    __tablename__ = "alerts"
    __table_args__ = (
        CheckConstraint("btrim(code) <> ''", name="ck_alerts_code_present"),
        CheckConstraint(
            "((risk_score BETWEEN 0 AND 29 AND severity = 'LOW') OR (risk_score BETWEEN 30 AND "
            "59 AND severity = 'MEDIUM') OR (risk_score BETWEEN 60 AND 79 AND severity = "
            "'HIGH') OR (risk_score BETWEEN 80 AND 100 AND severity = 'CRITICAL'))",
            name="ck_alerts_risk_severity",
        ),
        Index("ix_alerts_event_id", "event_id"),
        Index("ix_alerts_incident_id", "incident_id"),
    )

    code: Mapped[str] = mapped_column(Text, unique=True)
    event_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("events.id"))
    incident_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("incidents.id")
    )
    message: Mapped[str] = mapped_column(Text)
    risk_score: Mapped[int] = mapped_column(SmallInteger)
    severity: Mapped[str] = mapped_column(Text)


class SecurityPolicy(Record):
    __tablename__ = "security_policies"
    __table_args__ = (
        CheckConstraint("btrim(code) <> ''", name="ck_security_policies_code_present"),
        CheckConstraint(
            "defense_level BETWEEN 0 AND 3", name="ck_security_policies_defense_level"
        ),
    )

    code: Mapped[str] = mapped_column(Text, unique=True)
    name: Mapped[str] = mapped_column(Text)
    defense_level: Mapped[int] = mapped_column(SmallInteger)
    enabled: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))


class ResponseAction(Record):
    __tablename__ = "response_actions"
    __table_args__ = (
        CheckConstraint("btrim(code) <> ''", name="ck_response_actions_code_present"),
        CheckConstraint(
            "action_type IN ('ISOLATE', 'RELEASE', 'RESTORE')",
            name="ck_response_actions_action_type",
        ),
        CheckConstraint(
            "status IN ('PENDING', 'COMPLETED', 'FAILED')",
            name="ck_response_actions_status",
        ),
        Index("ix_response_actions_incident_id", "incident_id"),
        Index("ix_response_actions_policy_id", "policy_id"),
        Index("ix_response_actions_device_id", "device_id"),
    )

    code: Mapped[str] = mapped_column(Text, unique=True)
    incident_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("incidents.id")
    )
    policy_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("security_policies.id")
    )
    device_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("devices.id"))
    action_type: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text)


class Backup(Record):
    __tablename__ = "backups"
    __table_args__ = (
        CheckConstraint("btrim(code) <> ''", name="ck_backups_code_present"),
        CheckConstraint("version > 0", name="ck_backups_positive_version"),
        CheckConstraint("sha256 ~ '^[0-9a-f]{64}$'", name="ck_backups_sha256"),
        CheckConstraint(
            "status IN ('AVAILABLE', 'RESTORED')", name="ck_backups_status"
        ),
        UniqueConstraint(
            "file_asset_id", "version", name="uq_backups_file_asset_id_version"
        ),
    )

    code: Mapped[str] = mapped_column(Text, unique=True)
    file_asset_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("file_assets.id"))
    version: Mapped[int] = mapped_column(Integer)
    sha256: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text)


class AuditLog(Record):
    __tablename__ = "audit_logs"
    __table_args__ = (
        CheckConstraint(
            "(actor_type = 'USER' AND user_id IS NOT NULL) OR (actor_type = 'SYSTEM' AND "
            "user_id IS NULL)",
            name="ck_audit_logs_actor",
        ),
        CheckConstraint("btrim(action) <> ''", name="ck_audit_logs_action_present"),
        Index("ix_audit_logs_user_id", "user_id"),
    )

    user_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("users.id"))
    actor_type: Mapped[str] = mapped_column(Text)
    action: Mapped[str] = mapped_column(Text)
    target_code: Mapped[str | None] = mapped_column(Text)
