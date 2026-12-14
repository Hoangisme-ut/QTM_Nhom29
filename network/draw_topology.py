#!/usr/bin/env python3
"""Vẽ sơ đồ topology từ lab_config.yaml ra network/topology.png và topology.svg.

    python3 network/draw_topology.py        # cần Graphviz: sudo apt install graphviz
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from netlab.labconfig import load_config  # noqa: E402

COLORS = {10: "#dbeafe", 20: "#dcfce7", 30: "#fef3c7", 40: "#fee2e2", 50: "#ede9fe"}
FONT = "DejaVu Sans"


def to_dot(cfg) -> str:
    out = [
        "graph lab {",
        f'  graph [rankdir=TB, fontname="{FONT}", fontsize=12, nodesep=0.35, ranksep=0.8,',
        f'         label="{cfg.name}\\nFirewall r1 (vai trò pfSense) chặn mặc định giữa các VLAN", labelloc=t];',
        f'  node [fontname="{FONT}", fontsize=10, shape=box, style="rounded,filled", fillcolor=white];',
        f'  edge [fontname="{FONT}", fontsize=9];',
        f'  {cfg.router} [label="{cfg.router}\\nRouter/Firewall\\n(iptables, default deny)", '
        f'shape=box3d, fillcolor="#fecaca"];',
    ]
    for sw, role in cfg.switches.items():
        out.append(f'  {sw} [label="{sw}\\nOVS switch ({role})", shape=box, fillcolor="#e5e7eb"];')
    for v in cfg.vlans.values():
        hosts = [h for h in cfg.hosts.values() if h.vlan == v.id]
        out += [f"  subgraph cluster_v{v.id} {{",
                f'    label="VLAN {v.id} - {v.label}\\n{v.subnet}  gw {v.gateway}";',
                f'    style="rounded,filled"; fillcolor="{COLORS.get(v.id, "#f3f4f6")}"; color="#9ca3af";']
        if v.quarantine:
            out.append('    style="rounded,filled,dashed"; color="#dc2626"; penwidth=2;')
        for h in hosts:
            role = h.role.replace('"', "'")
            out.append(f'    {h.name} [label="{h.name}\\n{h.ip}\\n{role}"];')
        if not hosts:
            out.append(f'    q_{v.id} [label="(trống)\\nmáy nghi nhiễm được chuyển vào đây\\n'
                       f'dải {v.dhcp_pool[0]}–{v.dhcp_pool[1]}", style="dashed,rounded"];')
        out.append("  }")
    for h in cfg.hosts.values():
        out.append(f'  {h.name} -- {h.switch} [label="access {h.vlan}"];')
    for t in cfg.trunks:
        vids = ",".join(map(str, t.vlans))
        out.append(f'  {t.a} -- {t.b} [label="trunk 802.1Q\\n{vids}", penwidth=2.5];')
    for v in cfg.vlans.values():
        out.append(f'  {cfg.router} -- {cfg.router_switch} [label="{cfg.router}-v{v.id}\\n{v.gateway}", color="#b91c1c"];')
    for v in cfg.vlans.values():
        if v.quarantine and not any(h.vlan == v.id for h in cfg.hosts.values()):
            access = [s for s in cfg.switches if s != cfg.router_switch]
            if access:
                out.append(f'  q_{v.id} -- {access[0]} [style=dashed, label="isolate"];')
    out.append("}")
    return "\n".join(out) + "\n"


def main() -> int:
    cfg = load_config()
    dot_path = HERE / "topology.dot"
    dot_path.write_text(to_dot(cfg), encoding="utf-8")
    if not shutil.which("dot"):
        print(f"Đã ghi {dot_path}. Cài graphviz để xuất ảnh: sudo apt install graphviz")
        return 0
    for fmt in ("png", "svg"):
        args = ["dot", f"-T{fmt}", str(dot_path), "-o", str(HERE / f"topology.{fmt}")]
        if fmt == "png":
            args.insert(1, "-Gdpi=150")
        subprocess.run(args, check=True)
    print(f"Đã xuất {HERE / 'topology.png'} và {HERE / 'topology.svg'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
