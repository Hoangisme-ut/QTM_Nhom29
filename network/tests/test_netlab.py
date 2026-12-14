"""Offline checks for the network lab (no root, no Mininet).

    cd network && python3 -m pytest -q
"""

import copy
import ipaddress

import pytest
import yaml

from netlab.firewall import render_iptables, render_markdown
from netlab.labconfig import DEFAULT_CONFIG, ConfigError, load_config, parse_config
from netlab.policy import evaluate, load_policies, quarantine_ip

CFG = load_config()
POL = load_policies(CFG)
RAW_CFG = yaml.safe_load(DEFAULT_CONFIG.read_text(encoding="utf-8"))


def test_five_vlans_as_assigned():
    assert sorted(CFG.vlans) == [10, 20, 30, 40, 50]
    assert CFG.quarantine_vlan.id == 40


def test_every_zone_has_a_host_except_quarantine():
    used = {h.vlan for h in CFG.hosts.values()}
    assert used == {10, 20, 30, 50}


def _expected_verdicts(phase, isolated):
    for t in POL.tests[phase]:
        src_ip = isolated.get(t.src, CFG.hosts[t.src].ip)
        src_vlan = CFG.quarantine_vlan.id if t.src in isolated else CFG.hosts[t.src].vlan
        if t.dst in CFG.hosts:
            dst_ip = isolated.get(t.dst, CFG.hosts[t.dst].ip)
        else:
            dst_ip = ipaddress.IPv4Address(t.dst)
        v = evaluate(CFG, POL, src_ip, src_vlan, dst_ip, t.proto, t.port)
        yield t, ("allow" if v.allowed else "deny"), v


@pytest.mark.parametrize("phase,isolated", [
    ("baseline", {}),
    ("isolated", {"pc01": quarantine_ip(CFG, 0)}),
    ("released", {}),
])
def test_policy_matches_expected_results(phase, isolated):
    wrong = [f"{t.id}: expect {t.expect}, policy says {got} ({v.rule})"
             for t, got, v in _expected_verdicts(phase, isolated) if got != t.expect]
    assert not wrong, "\n".join(wrong)


def test_quarantine_rules_come_first():
    ids = [r.id for r in POL.forward]
    q = [i for i, rid in enumerate(ids) if rid.startswith("Q")]
    assert q == list(range(len(q))), "quarantine rules must be at the top"


def test_users_can_never_reach_backup():
    pc = CFG.hosts["pc01"]
    for proto, port in [("tcp", 22), ("tcp", 445), ("tcp", 9000), ("udp", 53), ("icmp", None)]:
        v = evaluate(CFG, POL, pc.ip, pc.vlan, CFG.hosts["bk01"].ip, proto, port)
        assert not v.allowed, (proto, port)


def test_iptables_ruleset_is_default_deny():
    text = render_iptables(POL)
    assert ":FORWARD DROP" in text and ":INPUT DROP" in text
    assert text.rstrip().endswith("COMMIT")
    assert "-A FORWARD -s 192.168.40.0/24 -d 0.0.0.0/0 -m comment" in text


def test_markdown_lists_every_rule():
    md = render_markdown(CFG, POL)
    for r in POL.forward + POL.router_input:
        assert f"| {r.id} |" in md


@pytest.mark.parametrize("mutate,message", [
    (lambda c: c["hosts"].append(dict(c["hosts"][0], name="pc09")), "already used"),
    (lambda c: c["hosts"][0].update(ip="192.168.20.99"), "not in VLAN"),
    (lambda c: c["vlans"][1].update(subnet="192.168.10.0/24", gateway="192.168.10.1",
                                    dhcp_pool=["192.168.10.100", "192.168.10.199"]), "overlap"),
    (lambda c: c["hosts"][0].update(ip="192.168.10.150"), "DHCP pool"),
    (lambda c: c["trunks"][0].update(vlans=[10]), "quarantine VLAN 40 is not trunked"),
    (lambda c: c["trunks"][0].update(vlans=[40]), "VLAN 10 is not trunked"),
])
def test_config_validation_catches_mistakes(mutate, message):
    bad = copy.deepcopy(RAW_CFG)
    mutate(bad)
    with pytest.raises(ConfigError, match=message):
        parse_config(bad)
