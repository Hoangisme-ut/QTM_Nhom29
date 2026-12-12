"""Render policies.yaml into an iptables ruleset for the lab router r1.

    python3 -m netlab.firewall            # print iptables-restore input
    python3 -m netlab.firewall --markdown # print the rule table for docs
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ in (None, ""):  # allow `python3 network/netlab/firewall.py`
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    __package__ = "netlab"

from .labconfig import load_config, LabConfig  # noqa: E402
from .policy import ANY, PROTOS, Policies, Rule, load_policies  # noqa: E402

LOG_PREFIX = "QTM-DROP"


def _net(n) -> str:
    return "0.0.0.0/0" if n == ANY else str(n)


def _rule_lines(chain: str, rule: Rule, log: bool) -> list[str]:
    lines = []
    target = "ACCEPT" if rule.action == "accept" else "DROP"
    comment = f'-m comment --comment "{rule.id}"'
    for src in rule.src:
        for dst in rule.dst:
            all_protos = len(rule.protos) == len(PROTOS) and not rule.ports
            for proto in ([None] if all_protos else rule.protos):
                base = f"-A {chain} -s {_net(src)} -d {_net(dst)}"
                if proto:
                    base += f" -p {proto}"
                if rule.ports and proto in ("tcp", "udp"):
                    ports = ",".join(map(str, rule.ports))
                    base += f" -m multiport --dports {ports}"
                if target == "DROP" and log:
                    lines.append(f'{base} {comment} -m limit --limit 20/min -j LOG '
                                 f'--log-prefix "{LOG_PREFIX} {rule.id} "')
                lines.append(f"{base} {comment} -j {target}")
    return lines


def render_iptables(pol: Policies) -> str:
    """iptables-restore input (filter table only)."""
    out = [
        "# Generated from network/policies.yaml - do not edit by hand",
        "*filter",
        ":INPUT DROP [0:0]",
        ":FORWARD DROP [0:0]",
        ":OUTPUT ACCEPT [0:0]",
        "-A INPUT -i lo -j ACCEPT",
    ]
    if pol.stateful:
        out += [
            "-A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT",
            "-A INPUT -m conntrack --ctstate INVALID -j DROP",
            "-A FORWARD -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT",
            "-A FORWARD -m conntrack --ctstate INVALID -j DROP",
        ]
    for rule in pol.router_input:
        out += _rule_lines("INPUT", rule, pol.log_drops)
    for rule in pol.forward:
        out += _rule_lines("FORWARD", rule, pol.log_drops)
    if pol.log_drops:
        for chain in ("INPUT", "FORWARD"):
            out.append(f'-A {chain} -m limit --limit 20/min -j LOG '
                       f'--log-prefix "{LOG_PREFIX} default-{chain.lower()} "')
    out.append("COMMIT")
    return "\n".join(out) + "\n"


def _fmt_proto(rule: Rule) -> str:
    protos = "any" if len(rule.protos) == 3 else "/".join(rule.protos)
    if rule.ports:
        return f"{protos} {','.join(map(str, rule.ports))}"
    return protos


def render_markdown(cfg: LabConfig, pol: Policies) -> str:
    rows = ["| ID | Nguồn | Đích | Giao thức/cổng | Hành động | Mục đích |",
            "|---|---|---|---|---|---|"]
    for rule in pol.forward:
        act = "✅ cho phép" if rule.action == "accept" else "⛔ chặn"
        rows.append(f"| {rule.id} | {rule.src_text} | {rule.dst_text} | {_fmt_proto(rule)} "
                    f"| {act} | {rule.desc} |")
    rows.append("| — | any | any | any | ⛔ chặn (mặc định) | Default deny giữa các VLAN |")
    rows += ["", "Lưu lượng tới chính firewall r1 (chain INPUT):", "",
             "| ID | Nguồn | Giao thức/cổng | Hành động | Mục đích |", "|---|---|---|---|---|"]
    for rule in pol.router_input:
        act = "✅ cho phép" if rule.action == "accept" else "⛔ chặn"
        rows.append(f"| {rule.id} | {rule.src_text} | {_fmt_proto(rule)} | {act} | {rule.desc} |")
    rows.append("| — | any | any | ⛔ chặn (mặc định) | |")
    return "\n".join(rows) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--markdown", action="store_true", help="print the rule table instead")
    args = ap.parse_args(argv)
    cfg = load_config()
    pol = load_policies(cfg)
    sys.stdout.write(render_markdown(cfg, pol) if args.markdown else render_iptables(pol))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
