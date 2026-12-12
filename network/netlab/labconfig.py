"""Load and validate network/lab_config.yaml (VLAN plan, hosts, switches)."""

from __future__ import annotations

import ipaddress
from dataclasses import dataclass, field
from pathlib import Path

import yaml

NETWORK_DIR = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = NETWORK_DIR / "lab_config.yaml"
MAX_IFNAME = 15  # Linux interface name limit


class ConfigError(ValueError):
    pass


@dataclass(frozen=True)
class Vlan:
    id: int
    name: str
    label: str
    subnet: ipaddress.IPv4Network
    gateway: ipaddress.IPv4Address
    dhcp_pool: tuple[ipaddress.IPv4Address, ipaddress.IPv4Address]
    quarantine: bool = False


@dataclass(frozen=True)
class Host:
    name: str
    vlan: int
    ip: ipaddress.IPv4Address
    switch: str
    role: str = ""


@dataclass(frozen=True)
class Trunk:
    a: str
    b: str
    vlans: tuple[int, ...]


@dataclass
class LabConfig:
    name: str
    vlans: dict[int, Vlan]
    router: str
    router_switch: str
    switches: dict[str, str]  # name -> role
    trunks: list[Trunk]
    hosts: dict[str, Host] = field(default_factory=dict)

    # ---- lookups -------------------------------------------------------
    def vlan_by_name(self, name: str) -> Vlan | None:
        for v in self.vlans.values():
            if v.name == name:
                return v
        return None

    @property
    def quarantine_vlan(self) -> Vlan:
        for v in self.vlans.values():
            if v.quarantine:
                return v
        raise ConfigError("no VLAN is marked quarantine: true")

    def vlan_of_ip(self, ip: ipaddress.IPv4Address) -> Vlan | None:
        for v in self.vlans.values():
            if ip in v.subnet:
                return v
        return None

    def is_gateway(self, ip: ipaddress.IPv4Address) -> bool:
        return any(v.gateway == ip for v in self.vlans.values())


def _ip(value, what: str) -> ipaddress.IPv4Address:
    try:
        return ipaddress.IPv4Address(str(value))
    except ValueError as exc:
        raise ConfigError(f"{what}: invalid IPv4 address {value!r}") from exc


def parse_config(data: dict) -> LabConfig:
    errors: list[str] = []

    vlans: dict[int, Vlan] = {}
    names: set[str] = set()
    for raw in data.get("vlans", []):
        vid = int(raw["id"])
        if not 1 <= vid <= 4094:
            errors.append(f"VLAN {vid}: id must be 1..4094")
        if vid in vlans:
            errors.append(f"VLAN {vid}: duplicate id")
        if raw["name"] in names:
            errors.append(f"VLAN {vid}: duplicate name {raw['name']}")
        names.add(raw["name"])
        subnet = ipaddress.IPv4Network(raw["subnet"], strict=True)
        gw = _ip(raw["gateway"], f"VLAN {vid} gateway")
        if gw not in subnet:
            errors.append(f"VLAN {vid}: gateway {gw} not in {subnet}")
        pool = tuple(_ip(p, f"VLAN {vid} dhcp_pool") for p in raw.get("dhcp_pool", []))
        if len(pool) != 2 or not all(p in subnet for p in pool) or pool[0] > pool[1]:
            errors.append(f"VLAN {vid}: dhcp_pool must be [start, end] inside {subnet}")
            pool = (gw, gw)
        vlans[vid] = Vlan(vid, raw["name"], raw.get("label", raw["name"]), subnet, gw,
                          pool, bool(raw.get("quarantine", False)))

    subnets = [v.subnet for v in vlans.values()]
    for i, a in enumerate(subnets):
        for b in subnets[i + 1:]:
            if a.overlaps(b):
                errors.append(f"subnets {a} and {b} overlap")
    if sum(v.quarantine for v in vlans.values()) != 1:
        errors.append("exactly one VLAN must have quarantine: true")

    switches = {s["name"]: s.get("role", "") for s in data.get("switches", [])}
    router = data["router"]["name"]
    router_switch = data["router"]["attach_to"]
    if router_switch not in switches:
        errors.append(f"router attach_to {router_switch!r} is not a switch")

    trunks = []
    for raw in data.get("trunks", []):
        a, b = raw["between"]
        for s in (a, b):
            if s not in switches:
                errors.append(f"trunk references unknown switch {s!r}")
        for vid in raw["vlans"]:
            if vid not in vlans:
                errors.append(f"trunk {a}-{b}: unknown VLAN {vid}")
        trunks.append(Trunk(a, b, tuple(raw["vlans"])))

    hosts: dict[str, Host] = {}
    used_ips = {v.gateway: f"gateway VLAN {v.id}" for v in vlans.values()}
    for raw in data.get("hosts", []):
        h = Host(raw["name"], int(raw["vlan"]), _ip(raw["ip"], raw["name"]),
                 raw["switch"], raw.get("role", ""))
        if h.name in hosts or h.name in switches or h.name == router:
            errors.append(f"host {h.name}: duplicate node name")
        if len(f"{h.switch}-{h.name}") > MAX_IFNAME:
            errors.append(f"host {h.name}: name too long for interface names")
        v = vlans.get(h.vlan)
        if v is None:
            errors.append(f"host {h.name}: unknown VLAN {h.vlan}")
        else:
            if h.ip not in v.subnet:
                errors.append(f"host {h.name}: {h.ip} not in VLAN {h.vlan} {v.subnet}")
            if v.dhcp_pool[0] <= h.ip <= v.dhcp_pool[1]:
                errors.append(f"host {h.name}: static {h.ip} inside DHCP pool")
        if h.ip in used_ips:
            errors.append(f"host {h.name}: IP {h.ip} already used by {used_ips[h.ip]}")
        used_ips[h.ip] = h.name
        if h.switch not in switches:
            errors.append(f"host {h.name}: unknown switch {h.switch}")
        elif h.switch != router_switch and not any(
            h.switch in (t.a, t.b) and h.vlan in t.vlans for t in trunks
        ):
            errors.append(f"host {h.name}: VLAN {h.vlan} is not trunked from {h.switch} to {router_switch}")
        hosts[h.name] = h

    # Isolation re-tags a host's access port to the quarantine VLAN, so that VLAN
    # must reach the router from every switch that has hosts.
    q_ids = [v.id for v in vlans.values() if v.quarantine]
    for sw in {h.switch for h in hosts.values()} - {router_switch}:
        if q_ids and not any(sw in (t.a, t.b) and q_ids[0] in t.vlans for t in trunks):
            errors.append(f"quarantine VLAN {q_ids[0]} is not trunked from {sw} to {router_switch}")

    if errors:
        raise ConfigError("lab_config.yaml is invalid:\n  - " + "\n  - ".join(errors))
    return LabConfig(data["lab"]["name"], vlans, router, router_switch, switches, trunks, hosts)


def load_config(path: str | Path = DEFAULT_CONFIG) -> LabConfig:
    with open(path, encoding="utf-8") as fh:
        return parse_config(yaml.safe_load(fh))
