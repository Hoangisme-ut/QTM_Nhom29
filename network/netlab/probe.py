"""Tiny TCP listener/connector used by the connectivity tests inside Mininet hosts.

    python3 probe.py listen 22 445 8000      # accept and close on each port (runs forever)
    python3 probe.py connect 192.168.20.10 445 # exit 0 = connected, 1 = refused, 2 = timeout
"""

from __future__ import annotations

import socket
import sys
import threading


def _serve(port: int) -> None:
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", port))
    srv.listen(16)
    while True:
        conn, _ = srv.accept()
        conn.close()


def listen(ports: list[int]) -> None:
    for port in ports:
        threading.Thread(target=_serve, args=(port,), daemon=True).start()
    threading.Event().wait()


def connect(host: str, port: int, timeout: float = 2.0) -> int:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return 0
    except ConnectionRefusedError:
        return 1
    except OSError:
        return 2


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "listen":
        listen([int(p) for p in sys.argv[2:]])
    elif len(sys.argv) >= 4 and sys.argv[1] == "connect":
        timeout = float(sys.argv[4]) if len(sys.argv) > 4 else 2.0
        sys.exit(connect(sys.argv[2], int(sys.argv[3]), timeout))
    else:
        print(__doc__)
        sys.exit(64)
