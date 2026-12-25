def test_auth_login_success(client):
    res = client.post("/api/auth/login", json={"username": "admin", "password": ""})
    assert res.status_code == 200
    data = res.json()
    assert "access_token" in data
    assert data["user"]["username"] == "admin"


def test_frontend_overview_and_timeseries(client):
    res = client.get("/api/overview")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] in ("healthy", "degraded", "critical")
    assert "protocol_distribution" in data
    assert "top_talkers" in data

    ts_res = client.get("/api/metrics/timeseries?window=1h")
    assert ts_res.status_code == 200
    assert isinstance(ts_res.json(), list)


def test_frontend_alerts_triage_and_nodes(client):
    create_res = client.post(
        "/api/alerts",
        json={
            "alert_type": "PORT_SCAN",
            "severity": "CRITICAL",
            "title": "Lab Port Scan",
            "description": "SYN sweep across lab subnet",
            "src_ip": "192.168.1.20",
            "dst_ip": "192.168.1.5",
            "protocol": "TCP",
        },
    )
    assert create_res.status_code == 201
    alert_id = create_res.json()["id"]

    list_res = client.get("/api/alerts?severity=all&limit=50")
    assert list_res.status_code == 200
    alerts = list_res.json()
    assert any(a["id"] == alert_id for a in alerts)

    patch_res = client.patch(f"/api/alerts/{alert_id}", json={"status": "acknowledged"})
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "acknowledged"
    assert patch_res.json()["is_resolved"] is False

    resolve_res = client.patch(f"/api/alerts/{alert_id}", json={"status": "resolved"})
    assert resolve_res.status_code == 200
    assert resolve_res.json()["status"] == "resolved"
    assert resolve_res.json()["is_resolved"] is True

    nodes_res = client.get("/api/nodes")
    assert nodes_res.status_code == 200
    assert isinstance(nodes_res.json(), list)

    edge_res = client.get("/api/edge/health")
    assert edge_res.status_code == 200
    assert "cpu_usage_pct" in edge_res.json()
