from enum import IntEnum, StrEnum
from typing import Annotated, Literal

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    IPvAnyAddress,
    IPvAnyNetwork,
    SecretStr,
)


class Payload(BaseModel):
    model_config = ConfigDict(extra="forbid")


Code = Annotated[str, Field(min_length=1, pattern=r"^\S+$")]


class DefenseLevel(IntEnum):
    NO_PROTECTION = 0
    DETECTION_ONLY = 1
    DETECTION_AND_PREVENTION = 2
    FULL_PROTECTION = 3


class Severity(StrEnum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class Login(Payload):
    username: Code
    password: SecretStr


class Token(Payload):
    access_token: str
    token_type: Literal["bearer"]


class Device(Payload):
    device_id: Code
    name: str
    ip_address: IPvAnyAddress
    zone: Code
    status: Literal["ONLINE", "OFFLINE", "ISOLATED"]


class Zone(Payload):
    zone: Code
    vlan_id: int
    subnet: IPvAnyNetwork


class Link(Payload):
    source: Code
    destination: Code


class Topology(Payload):
    zones: list[Zone]
    devices: list[Device]
    gateway: Code
    links: list[Link]


class Scenario(Payload):
    scenario_id: Code
    name: str
    purpose: str


class StartRun(Payload):
    scenario_id: Code
    defense_level: DefenseLevel


class RunRef(Payload):
    simulation_id: Code


class RunStarted(RunRef, StartRun):
    status: Literal["RUNNING"]


class RunStopped(RunRef):
    status: Literal["STOPPED"]


class ResetResult(Payload):
    status: Literal["RESET"]


class Event(Payload):
    event_id: Code
    simulation_id: Code
    device_id: Code
    source_ip: IPvAnyAddress
    event_type: Code
    timestamp: AwareDatetime
    file_id: Code | None = None
    zone: Code
    is_simulated: Literal[True]


class EventReceipt(Payload):
    event_id: Code
    status: Literal["ACCEPTED"]


class Risk(Payload):
    risk_score: int = Field(ge=0, le=100)
    severity: Severity


class Alert(Risk):
    alert_id: Code
    event_id: Code
    device_id: Code
    message: str


class Incident(Risk):
    incident_id: Code
    simulation_id: Code
    device_id: Code
    title: str
    status: Literal["OPEN", "RESOLVED"]


class DeviceState(Payload):
    device_id: Code
    status: Literal["ONLINE", "ISOLATED"]


class FileRef(Payload):
    file_id: Code


class BackupRef(Payload):
    backup_id: Code


class BackupResult(BackupRef, FileRef):
    status: Literal["AVAILABLE", "RESTORED"]


class Metrics(Payload):
    is_sample: Literal[True]
    note: Literal["không phải kết quả đo thực tế"]
    detection_rate_pct: float
    false_positive_rate_pct: float
    mttd_seconds: float
    mttc_seconds: float
    mttr_seconds: float
    data_protection_rate_pct: float
    recovery_rate_pct: float
    network_impact_devices: int
    cpu_overhead_pct: float
    ram_overhead_mib: float
