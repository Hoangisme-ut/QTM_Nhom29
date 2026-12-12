#!/usr/bin/env python3
"""Lab mạng QTM-Nhom29 trên Mininet: 5 VLAN, 2 switch Open vSwitch, router/firewall r1.

Mọi thông số đọc từ lab_config.yaml (VLAN, IP, host) và policies.yaml (ACL, kịch bản test).

    sudo python3 network/topology.py              # dựng lab và mở Mininet CLI
    sudo python3 network/topology.py --test       # dựng lab, chạy toàn bộ test, ghi results/, thoát
    sudo python3 network/topology.py --datapath user ...   # khi máy không có module kernel openvswitch

Lệnh thêm trong CLI:
    isolate pc01     chuyển pc01 sang VLAN 40 (cô lập), cấp IP trong dải quarantine
    release pc01     đưa pc01 về VLAN và IP gốc
    fwtest [phase]   chạy test của một phase (baseline/isolated/released) theo trạng thái hiện tại
    fwrules          xem luật firewall và bộ đếm gói trên r1
"""

from __future__ import annotations

import argparse
import datetime as dt
import ipaddress
import json
import os
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from netlab.firewall import render_iptables  # noqa: E402
from netlab.labconfig import LabConfig, load_config  # noqa: E402
from netlab.policy import Policies, TestCase, evaluate, load_policies, quarantine_ip  # noqa: E402

try:
    from mininet.cli import CLI
    from mininet.log import info, setLogLevel
    from mininet.net import Mininet
    from mininet.node import Node, OVSSwitch
except ImportError:  # pragma: no cover - only on machines without Mininet
    sys.exit("Cần cài Mininet: sudo apt install mininet openvswitch-switch")

PROBE = HERE / "netlab" / "probe.py"
RESULTS = HERE / "results"


class LinuxRouter(Node):
    """Linux host with IP forwarding: plays the pfSense firewall role."""

    def config(self, **params):
        super().config(**params)
        self.cmd("sysctl -qw net.ipv4.ip_forward=1")

    def terminate(self):
        self.cmd("sysctl -qw net.ipv4.ip_forward=0")
        super().terminate()


class Lab:
    def __init__(self, cfg: LabConfig, pol: Policies, datapath: str = "kernel"):
        self.cfg, self.pol, self.datapath = cfg, pol, datapath
        self.isolated: dict[str, ipaddress.IPv4Address] = {}
        self.net: Mininet | None = None
        self._listening = False

    # ---- build -----------------------------------------------------------
    @staticmethod
    def access_port(switch: str, node: str) -> str:
        return f"{switch}-{node}"

    def build(self) -> Mininet:
        cfg = self.cfg
        net = Mininet(controller=None, switch=OVSSwitch, build=False, autoSetMacs=True)
        for i, sw in enumerate(cfg.switches, start=1):
            net.addSwitch(sw, dpid=f"{i:016x}", failMode="standalone", datapath=self.datapath)
        router = net.addHost(cfg.router, cls=LinuxRouter, ip=None)

        for h in cfg.hosts.values():
            v = cfg.vlans[h.vlan]
            net.addHost(h.name, ip=f"{h.ip}/{v.subnet.prefixlen}", defaultRoute=f"via {v.gateway}")
            net.addLink(h.name, h.switch, intfName1=f"{h.name}-eth0",
                        intfName2=self.access_port(h.switch, h.name))

        # One router leg per VLAN, each on an access port of the core switch
        # (same as a pfSense box with one NIC per VLAN, no 802.1Q needed on the router).
        for v in cfg.vlans.values():
            net.addLink(router, cfg.router_switch, intfName1=f"{cfg.router}-v{v.id}",
                        intfName2=self.access_port(cfg.router_switch, f"{cfg.router}v{v.id}"),
                        params1={"ip": f"{v.gateway}/{v.subnet.prefixlen}"})

        for t in cfg.trunks:
            net.addLink(t.a, t.b, intfName1=f"{t.a}-{t.b}", intfName2=f"{t.b}-{t.a}")

        net.build()
        net.start()
        self.net = net
        self._configure_vlans()
        self._disable_tx_offload()
        self.apply_firewall()
        return net

    def _disable_tx_offload(self):
        """veth pairs leave TCP checksums to the NIC (offload); behind the OVS userspace
        datapath they reach r1 unfinished and conntrack marks them INVALID.
        Compute checksums in software on every lab interface (harmless on kernel datapath)."""
        for node in self.net.hosts:
            for intf in node.intfList():
                if intf.name != "lo":
                    node.cmd(f"ethtool -K {intf.name} tx off >/dev/null 2>&1")

    def _ovs(self, *args: str) -> str:
        return self.net.switches[0].cmd("ovs-vsctl " + " ".join(args))

    def _configure_vlans(self):
        cfg = self.cfg
        for h in cfg.hosts.values():
            self._ovs("set port", self.access_port(h.switch, h.name), f"tag={h.vlan}")
        for v in cfg.vlans.values():
            self._ovs("set port", self.access_port(cfg.router_switch, f"{cfg.router}v{v.id}"), f"tag={v.id}")
        for t in cfg.trunks:
            vids = ",".join(map(str, t.vlans))
            self._ovs("set port", f"{t.a}-{t.b}", f"trunks={vids}")
            self._ovs("set port", f"{t.b}-{t.a}", f"trunks={vids}")

    def apply_firewall(self):
        router = self.net.get(self.cfg.router)
        with tempfile.NamedTemporaryFile("w", suffix=".rules", delete=False) as fh:
            fh.write(render_iptables(self.pol))
            path = fh.name
        out = router.cmd(f"iptables-restore < {path}; echo rc=$?")
        os.unlink(path)
        if "rc=0" not in out and self.pol.log_drops:
            # Some kernels (containers) have no LOG target: retry without logging.
            info("*** LOG target không dùng được, áp luật không ghi log\n")
            self.pol.log_drops = False
            return self.apply_firewall()
        if "rc=0" not in out:
            raise RuntimeError(f"iptables-restore failed on {self.cfg.router}: {out}")

    # ---- isolation (response action) --------------------------------------
    def isolate(self, name: str) -> ipaddress.IPv4Address:
        cfg = self.cfg
        if name not in cfg.hosts:
            raise ValueError(f"không có host {name}")
        if name in self.isolated:
            return self.isolated[name]
        h, q = cfg.hosts[name], cfg.quarantine_vlan
        qip = quarantine_ip(cfg, len(self.isolated))
        self._ovs("set port", self.access_port(h.switch, h.name), f"tag={q.id}")
        node = self.net.get(name)
        node.cmd(f"ip addr flush dev {name}-eth0")
        node.cmd(f"ip addr add {qip}/{q.subnet.prefixlen} dev {name}-eth0")
        node.cmd(f"ip route replace default via {q.gateway}")
        self.isolated[name] = qip
        self._flush_neighbors()
        return qip

    def release(self, name: str):
        cfg = self.cfg
        if name not in self.isolated:
            return
        h, v = cfg.hosts[name], cfg.vlans[cfg.hosts[name].vlan]
        self._ovs("set port", self.access_port(h.switch, h.name), f"tag={h.vlan}")
        node = self.net.get(name)
        node.cmd(f"ip addr flush dev {name}-eth0")
        node.cmd(f"ip addr add {h.ip}/{v.subnet.prefixlen} dev {name}-eth0")
        node.cmd(f"ip route replace default via {v.gateway}")
        del self.isolated[name]
        self._flush_neighbors()

    def _flush_neighbors(self):
        for node in self.net.hosts:
            node.cmd("ip neigh flush all")
        # Old connections from before the move must not survive in conntrack.
        self.net.get(self.cfg.router).cmd("conntrack -F 2>/dev/null")

    # ---- tests -------------------------------------------------------------
    def current_ip(self, name: str) -> ipaddress.IPv4Address:
        return self.isolated.get(name, self.cfg.hosts[name].ip)

    def current_vlan(self, name: str) -> int:
        return self.cfg.quarantine_vlan.id if name in self.isolated else self.cfg.hosts[name].vlan

    def start_listeners(self):
        if self._listening:
            return
        self._listening = True
        ports = sorted({t.port for tests in self.pol.tests.values() for t in tests
                        if t.proto == "tcp"})
        py = sys.executable
        for name in self.cfg.hosts:
            node = self.net.get(name)
            node.cmd(f"{py} {PROBE} listen {' '.join(map(str, ports))} >/dev/null 2>&1 &")
        router = self.net.get(self.cfg.router)
        router.cmd(f"{py} {PROBE} listen {' '.join(map(str, ports))} >/dev/null 2>&1 &")
        time.sleep(1.0)

    def run_case(self, t: TestCase) -> dict:
        src = self.net.get(t.src)
        dst_ip = self.current_ip(t.dst) if t.dst in self.cfg.hosts else ipaddress.IPv4Address(t.dst)
        if t.proto == "icmp":
            out = src.cmd(f"ping -c 2 -W 1 {dst_ip}")
            ok = " 0 received" not in out and "received" in out
            detail = "reply" if ok else "no reply"
        elif t.proto == "tcp":
            rc = src.cmd(f"{sys.executable} {PROBE} connect {dst_ip} {t.port} 2; echo $?").strip()
            rc = rc.splitlines()[-1] if rc else "?"
            ok = rc == "0"
            detail = {"0": "connected", "1": "refused", "2": "timeout"}.get(rc, f"rc={rc}")
        else:
            raise ValueError(f"test {t.id}: proto {t.proto} not supported by the runner")
        verdict = evaluate(self.cfg, self.pol, self.current_ip(t.src), self.current_vlan(t.src),
                           dst_ip, t.proto, t.port)
        actual = "allow" if ok else "deny"
        return {
            "id": t.id, "desc": t.desc, "src": t.src, "src_ip": str(self.current_ip(t.src)),
            "dst": t.dst, "dst_ip": str(dst_ip), "proto": t.proto, "port": t.port,
            "expect": t.expect, "actual": actual, "detail": detail,
            "rule": verdict.rule, "path": verdict.path,
            "result": "PASS" if actual == t.expect else "FAIL",
        }

    def run_phase(self, phase: str) -> list[dict]:
        return [self.run_case(t) for t in self.pol.tests.get(phase, [])]

    def router_counters(self) -> str:
        return self.net.get(self.cfg.router).cmd("iptables -L -v -n --line-numbers")

    def stop(self):
        if self.net:
            for node in self.net.hosts:
                node.cmd("kill %% 2>/dev/null; pkill -f 'probe.py listen' 2>/dev/null")
            self.net.stop()


# ---------------------------------------------------------------------------
def run_all_tests(lab: Lab, target: str = "pc01") -> dict[str, list[dict]]:
    lab.start_listeners()
    results = {"baseline": lab.run_phase("baseline")}
    qip = lab.isolate(target)
    info(f"*** Đã cô lập {target} -> VLAN {lab.cfg.quarantine_vlan.id}, IP {qip}\n")
    results["isolated"] = lab.run_phase("isolated")
    lab.release(target)
    info(f"*** Đã đưa {target} về VLAN gốc\n")
    results["released"] = lab.run_phase("released")
    return results


PHASE_TITLES = {
    "baseline": "Giai đoạn 1 - Bình thường",
    "isolated": "Giai đoạn 2 - Sau khi cô lập pc01 sang VLAN 40",
    "released": "Giai đoạn 3 - Sau khi đưa pc01 về VLAN 10",
}


def write_results(lab: Lab, results: dict[str, list[dict]], datapath: str) -> tuple[int, int]:
    RESULTS.mkdir(exist_ok=True)
    now = dt.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z")
    rows = [r for phase in results.values() for r in phase]
    passed = sum(r["result"] == "PASS" for r in rows)
    lines = [
        "# Kết quả kiểm chứng kết nối giữa các zone",
        "",
        f"- Thời điểm chạy: {now}",
        f"- Lệnh: `sudo python3 network/topology.py --test --datapath {datapath}`",
        f"- Tổng: **{passed}/{len(rows)} PASS**",
        "- `allow` = ping có trả lời / TCP kết nối được; `deny` = không trả lời / timeout (bị firewall chặn).",
        "- Cột *Luật* là luật trong `policies.yaml` quyết định kết quả (`L2` = cùng VLAN, không qua firewall).",
        "",
    ]
    for phase, items in results.items():
        lines += [f"## {PHASE_TITLES.get(phase, phase)}", "",
                  "| ID | Kiểm tra | Nguồn | Đích | Giao thức | Mong đợi | Thực tế | Luật | Kết quả |",
                  "|---|---|---|---|---|---|---|---|---|"]
        for r in items:
            proto = r["proto"].upper() + (f"/{r['port']}" if r["port"] else "")
            mark = "✅ PASS" if r["result"] == "PASS" else "❌ FAIL"
            lines.append(f"| {r['id']} | {r['desc']} | {r['src']} ({r['src_ip']}) | "
                         f"{r['dst']} ({r['dst_ip']}) | {proto} | {r['expect']} | "
                         f"{r['actual']} ({r['detail']}) | {r['rule']} | {mark} |")
        lines.append("")
    (RESULTS / "connectivity.md").write_text("\n".join(lines), encoding="utf-8")
    (RESULTS / "connectivity.json").write_text(
        json.dumps({"generated_at": now, "passed": passed, "total": len(rows), "phases": results},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (RESULTS / "iptables-counters.txt").write_text(lab.router_counters(), encoding="utf-8")
    return passed, len(rows)


class LabCLI(CLI):
    lab: Lab | None = None

    def do_isolate(self, line):
        """isolate <host>: chuyển host sang VLAN cô lập."""
        for name in line.split():
            print(f"{name} -> {self.lab.isolate(name)} (VLAN {self.lab.cfg.quarantine_vlan.id})")

    def do_release(self, line):
        """release <host>: đưa host về VLAN gốc."""
        for name in line.split():
            self.lab.release(name)
            print(f"{name} -> {self.lab.cfg.hosts[name].ip} (VLAN {self.lab.cfg.hosts[name].vlan})")

    def do_fwtest(self, line):
        """fwtest [baseline|isolated|released]: chạy test của phase."""
        self.lab.start_listeners()
        for r in self.lab.run_phase(line.strip() or "baseline"):
            print(f"{r['result']}  {r['id']:4} {r['src']:>6} -> {r['dst']:<12} {r['proto']}/{r['port'] or '-':<5}"
                  f" expect={r['expect']:<5} actual={r['actual']:<5} rule={r['rule']}  {r['desc']}")

    def do_fwrules(self, _line):
        """fwrules: in luật iptables và bộ đếm gói trên router."""
        print(self.lab.router_counters())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--test", action="store_true", help="chạy toàn bộ test rồi thoát")
    ap.add_argument("--datapath", choices=["kernel", "user"], default="kernel",
                    help="datapath của Open vSwitch (user = không cần module kernel)")
    ap.add_argument("--isolate-target", default="pc01", help="host dùng cho kịch bản cô lập")
    args = ap.parse_args(argv)

    if os.geteuid() != 0:
        sys.exit("Mininet cần quyền root: sudo python3 network/topology.py ...")
    setLogLevel("info")
    cfg = load_config()
    pol = load_policies(cfg)
    lab = Lab(cfg, pol, args.datapath)
    try:
        lab.build()
        if args.test:
            results = run_all_tests(lab, args.isolate_target)
            passed, total = write_results(lab, results, args.datapath)
            print(f"\n=== {passed}/{total} PASS - chi tiết: {RESULTS / 'connectivity.md'} ===")
            for phase in results.values():
                for r in phase:
                    if r["result"] == "FAIL":
                        print(f"FAIL {r['id']}: {r['desc']} (expect {r['expect']}, got {r['actual']})")
            return 0 if passed == total else 1
        LabCLI.lab = lab
        LabCLI(lab.net)
        return 0
    finally:
        lab.stop()


if __name__ == "__main__":
    raise SystemExit(main())
