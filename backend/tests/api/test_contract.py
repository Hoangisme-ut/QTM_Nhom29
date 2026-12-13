import pytest


EVENT = {
    "event_id": "EVT-00001",
    "simulation_id": "SIM-001",
    "device_id": "PC-01",
    "source_ip": "192.168.10.10",
    "event_type": "FILE_CHANGE_SIMULATED",
    "timestamp": "2026-12-12T00:00:00Z",
    "file_id": "FILE-001",
    "zone": "USER_NETWORK",
    "is_simulated": True,
}


def test_login(client):
    response = client.post(
        "/api/auth/login", json={"username": "admin", "password": "demo"}
    )
    assert response.status_code == 200
    assert response.json() == {
        "access_token": "ransomshield-sample-token",
        "token_type": "bearer",
    }


def test_devices(client):
    devices = client.get("/api/devices").json()
    assert {device["ip_address"] for device in devices} == {
        "192.168.10.10",
        "192.168.10.11",
        "192.168.20.10",
        "192.168.20.20",
        "192.168.30.10",
        "192.168.50.10",
    }


def test_topology(client):
    topology = client.get("/api/network/topology").json()
    admin = next(
        device for device in topology["devices"] if device["device_id"] == "ADMIN-PC"
    )
    zones = {zone["zone"]: zone["vlan_id"] for zone in topology["zones"]}
    assert zones[admin["zone"]] == 50
    assert set(zones.values()) == {10, 20, 30, 40, 50}
    nodes = {device["device_id"] for device in topology["devices"]} | {
        topology["gateway"]
    }
    assert all(
        {link["source"], link["destination"]} <= nodes for link in topology["links"]
    )


def test_scenarios(client):
    assert [item["scenario_id"] for item in client.get("/api/scenarios").json()] == [
        f"SC{number:02d}" for number in range(1, 9)
    ]


@pytest.mark.parametrize("level", [0, 1, 2, 3])
def test_start(client, level):
    params = {"scenario_id": "SC02", "defense_level": level}
    assert client.post("/api/simulation/start", json=params).json() == {
        **params,
        "simulation_id": "SIM-001",
        "status": "RUNNING",
    }


@pytest.mark.parametrize(
    ("path", "body", "expected"),
    [
        (
            "/simulation/stop",
            {"simulation_id": "SIM-001"},
            {"simulation_id": "SIM-001", "status": "STOPPED"},
        ),
        ("/simulation/reset", None, {"status": "RESET"}),
        ("/events", EVENT, {"event_id": EVENT["event_id"], "status": "ACCEPTED"}),
        ("/devices/PC-02/isolate", None, {"device_id": "PC-02", "status": "ISOLATED"}),
        ("/devices/PC-02/release", None, {"device_id": "PC-02", "status": "ONLINE"}),
        (
            "/backups",
            {"file_id": "FILE-001"},
            {"file_id": "FILE-001", "backup_id": "BKP-001", "status": "AVAILABLE"},
        ),
        (
            "/recovery/restore",
            {"backup_id": "BKP-001"},
            {"file_id": "FILE-001", "backup_id": "BKP-001", "status": "RESTORED"},
        ),
    ],
)
def test_sample_action(client, path, body, expected):
    response = client.post("/api" + path, json=body)
    assert response.status_code == 200
    assert response.json() == expected


@pytest.mark.parametrize(
    ("path", "key"), [("alerts", "event_id"), ("incidents", "incident_id")]
)
def test_risk(client, path, key):
    (record,) = client.get("/api/" + path).json()
    assert record[key] and record["device_id"] == "PC-01"
    assert (record["risk_score"], record["severity"]) == (85, "CRITICAL")


def test_metrics(client):
    metrics = client.get("/api/reports/metrics").json()
    assert metrics.pop("is_sample") is True
    assert metrics.pop("note") == "không phải kết quả đo thực tế"
    assert set(metrics) == {
        "detection_rate_pct",
        "false_positive_rate_pct",
        "mttd_seconds",
        "mttc_seconds",
        "mttr_seconds",
        "data_protection_rate_pct",
        "recovery_rate_pct",
        "network_impact_devices",
        "cpu_overhead_pct",
        "ram_overhead_mib",
    }


def test_event_excludes_evaluation_label(client):
    assert (
        client.post(
            "/api/events", json={**EVENT, "evaluation_label": "ABNORMAL"}
        ).status_code
        == 422
    )


def test_websocket(client):
    with client.websocket_connect("/ws/events") as ws:
        first = ws.receive_json()
        assert first == EVENT
        for index in (2, 3):
            event = ws.receive_json()
            assert event.keys() == first.keys()
            assert event["event_id"] == f"EVT-0000{index}"
        ws.send_text("client still connected")


def test_swagger(client):
    assert client.get("/docs").status_code == 200
    paths = client.get("/openapi.json").json()["paths"]
    assert all(path.startswith("/api/") for path in paths)
    assert sum(len(operations) for operations in paths.values()) == 15


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
