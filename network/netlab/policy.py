"""Load network/policies.yaml and evaluate it offline (no Mininet, no root).

The evaluator mirrors what the iptables ruleset on r1 does, so the expected
results in `tests:` can be checked in CI before anyone boots the lab.
"""

from __future__ import annotations

import ipaddress
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .labconfig import NETWORK_DIR, ConfigError, LabConfig

DEFAULT_POLICIES = NETWORK_DIR / "policies.yaml"
PROTOS = ("tcp", "udp", "icmp")
ANY = ipaddress.IPv4Network("0.0.0.0/0")


@dataclass(frozen=True)
class Rule:
    id: str
    desc: str
    src: tuple[ipaddress.IPv4Network, ...]
    dst: tuple[ipaddress.IPv4Network, ...]
    protos: tuple[str, ...]          # subset of PROTOS
    ports: tuple[int, ...]           # empty = all ports
    action: str                      # accept | drop
    src_text: str = ""
    dst_text: str = ""

    def matches(self, src, dst, proto: str, port: int | None) -> bool:
        if proto not in self.protos:
            return False
        if not any(src in n for n in self.src) or not any(dst in n for n in self.dst):
            return False
        if self.ports and proto in ("tcp", "udp"):
            return port in self.ports
        return True


@dataclass(frozen=True)
class TestCase:
    id: str
    src: str
    dst: str
    proto: str
    port: int | None
    expect: str
    desc: str = ""


@dataclass
class Policies:
    default_action: str
    stateful: bool
    log_drops: bool
    forward: list[Rule]
    router_input: list[Rule]
    tests: dict[str, list[TestCase]] = field(default_factory=dict)


def resolve_endpoint(cfg: LabConfig, value) -> tuple[ipaddress.IPv4Network, ...]:
    """Zone name, host name, IP/CIDR, 'any', or a list of those -> networks."""
    if isinstance(value, list):
        out: list[ipaddress.IPv4Network] = []
        for item in value:
            out.extend(resolve_endpoint(cfg, item))
        return tuple(out)
    text = str(value)
    if text == "any":
        return (ANY,)
    vlan = cfg.vlan_by_name(text)
    if vlan is not None:
        return (vlan.subnet,)
    if text in cfg.hosts:
        return (ipaddress.IPv4Network(f"{cfg.hosts[text].ip}/32"),)
    try:
        return (ipaddress.IPv4Network(text, strict=False),)
    except ValueError as exc:
        raise ConfigError(f"unknown endpoint {text!r} (not a zone, host, IP or 'any')") from exc


def _endpoint_text(value) -> str:
    return ", ".join(map(str, value)) if isinstance(value, list) else str(value)


def _parse_rule(cfg: LabConfig, raw: dict) -> Rule:
    proto = raw.get("proto", "any")
    protos = tuple(PROTOS) if proto == "any" else tuple(proto if isinstance(proto, list) else [proto])
    for p in protos:
        if p not in PROTOS:
            raise ConfigError(f"rule {raw['id']}: unknown proto {p!r}")
    ports = tuple(int(p) for p in raw.get("ports", []))
    if ports and not set(protos) <= {"tcp", "udp"}:
        raise ConfigError(f"rule {raw['id']}: ports only make sense with tcp/udp")
    action = raw["action"]
    if action not in ("accept", "drop"):
        raise ConfigError(f"rule {raw['id']}: action must be accept or drop")
    return Rule(
        id=raw["id"], desc=raw.get("desc", ""),
        src=resolve_endpoint(cfg, raw.get("src", "any")),
        dst=resolve_endpoint(cfg, raw.get("dst", "any")),
        protos=protos, ports=ports, action=action,
        src_text=_endpoint_text(raw.get("src", "any")),
        dst_text=_endpoint_text(raw.get("dst", "any")),
    )


def parse_policies(cfg: LabConfig, data: dict) -> Policies:
    forward = [_parse_rule(cfg, r) for r in data.get("forward_rules", [])]
    router_input = [_parse_rule(cfg, r) for r in data.get("router_input_rules", [])]
    ids = [r.id for r in forward + router_input]
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        raise ConfigError(f"duplicate rule ids: {sorted(dupes)}")
    tests: dict[str, list[TestCase]] = {}
    for phase, items in (data.get("tests") or {}).items():
        tests[phase] = []
        for t in items:
            if t["src"] not in cfg.hosts:
                raise ConfigError(f"test {t['id']}: src must be a host name")
            if t["expect"] not in ("allow", "deny"):
                raise ConfigError(f"test {t['id']}: expect must be allow or deny")
            if t["proto"] in ("tcp", "udp") and "port" not in t:
                raise ConfigError(f"test {t['id']}: tcp/udp test needs a port")
            tests[phase].append(TestCase(t["id"], t["src"], str(t["dst"]), t["proto"],
                                         t.get("port"), t["expect"], t.get("desc", "")))
    default = data.get("default_action", "drop")
    if default != "drop":
        raise ConfigError("default_action must be drop (default deny)")
    return Policies(default, bool(data.get("stateful", True)), bool(data.get("log_drops", True)),
                    forward, router_input, tests)


def load_policies(cfg: LabConfig, path: str | Path = DEFAULT_POLICIES) -> Policies:
    with open(path, encoding="utf-8") as fh:
        return parse_policies(cfg, yaml.safe_load(fh))


# ---------------------------------------------------------------------------
# Offline evaluation
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Verdict:
    allowed: bool
    path: str          # "L2" (same VLAN), "forward", "router-input"
    rule: str          # matching rule id, or "default"


def first_match(rules: list[Rule], src, dst, proto, port) -> Rule | None:
    for rule in rules:
        if rule.matches(src, dst, proto, port):
            return rule
    return None


def evaluate(cfg: LabConfig, pol: Policies, src_ip, src_vlan: int, dst_ip,
             proto: str, port: int | None) -> Verdict:
    """What happens to a new connection from src_ip (in src_vlan) to dst_ip."""
    src_ip = ipaddress.IPv4Address(str(src_ip))
    dst_ip = ipaddress.IPv4Address(str(dst_ip))
    vlan = cfg.vlans[src_vlan]
    if dst_ip == vlan.gateway or cfg.is_gateway(dst_ip):
        # Packets to any of r1's own addresses hit the INPUT chain.
        rule = first_match(pol.router_input, src_ip, dst_ip, proto, port)
        return Verdict(bool(rule and rule.action == "accept"), "router-input",
                       rule.id if rule else "default")
    if dst_ip in vlan.subnet:
        return Verdict(True, "L2", "-")
    rule = first_match(pol.forward, src_ip, dst_ip, proto, port)
    return Verdict(bool(rule and rule.action == "accept"), "forward",
                   rule.id if rule else "default")


def host_state(cfg: LabConfig, isolated: dict[str, ipaddress.IPv4Address] | None = None):
    """Current (ip, vlan) of every host, given hosts moved to quarantine."""
    isolated = isolated or {}
    q = cfg.quarantine_vlan
    state = {}
    for name, h in cfg.hosts.items():
        state[name] = (isolated[name], q.id) if name in isolated else (h.ip, h.vlan)
    return state


def quarantine_ip(cfg: LabConfig, index: int) -> ipaddress.IPv4Address:
    start, end = cfg.quarantine_vlan.dhcp_pool
    ip = start + index
    if ip > end:
        raise ConfigError("quarantine DHCP pool exhausted")
    return ip
