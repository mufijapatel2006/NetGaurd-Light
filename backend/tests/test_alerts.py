def test_create_alert(client):
    payload = {
        "severity": "HIGH",
        "alert_type": "PORT_SCAN",
        "title": "Port Scan Detected on Workstation 10",
        "description": "Probe from 203.0.113.88",
        "status": "NEW",
    }
    response = client.post("/api/v1/alerts", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["severity"] == "HIGH"
    assert data["status"] == "NEW"
    assert "id" in data


def test_update_alert_status(client):
    # Create alert
    payload = {
        "severity": "CRITICAL",
        "alert_type": "DDOS_FLOOD",
        "title": "Severe bandwidth saturation",
        "description": "Packet rate above 5000 pps",
        "status": "NEW",
    }
    create_res = client.post("/api/v1/alerts", json=payload)
    alert_id = create_res.json()["id"]

    # Acknowledge
    ack_res = client.patch(
        f"/api/v1/alerts/{alert_id}", json={"status": "ACKNOWLEDGED"}
    )
    assert ack_res.status_code == 200
    assert ack_res.json()["status"] == "ACKNOWLEDGED"

    # Resolve
    res_res = client.patch(f"/api/v1/alerts/{alert_id}", json={"status": "RESOLVED"})
    assert res_res.status_code == 200
    assert res_res.json()["status"] == "RESOLVED"
    assert res_res.json()["resolved_at"] is not None


def test_get_alert_stats(client):
    response = client.get("/api/v1/alerts/stats")
    assert response.status_code == 200
    data = response.json()
    assert "total_alerts" in data
    assert "critical_count" in data
    assert data["total_alerts"] >= 2
