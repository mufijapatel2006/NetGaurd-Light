def test_record_qos_metric(client):
    payload = {
        "interface_name": "eth0",
        "throughput_mbps": 42.5,
        "bandwidth_util_pct": 32.1,
        "latency_ms": 14.8,
        "packet_loss_pct": 0.2,
        "jitter_ms": 2.1,
    }
    response = client.post("/api/v1/qos/metrics", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["throughput_mbps"] == 42.5
    assert data["interface_name"] == "eth0"
    assert "id" in data


def test_get_current_qos(client):
    response = client.get("/api/v1/qos/current?interface=eth0")
    assert response.status_code == 200
    data = response.json()
    assert "network_health" in data
    assert data["current_throughput_mbps"] == 42.5
    assert data["network_health"] in ["EXCELLENT", "GOOD", "DEGRADED", "POOR"]


def test_get_qos_history(client):
    # Add a second data point
    payload = {
        "interface_name": "eth0",
        "throughput_mbps": 88.0,
        "bandwidth_util_pct": 75.0,
        "latency_ms": 95.0,
        "packet_loss_pct": 5.2,
        "jitter_ms": 18.0,
    }
    client.post("/api/v1/qos/metrics", json=payload)

    response = client.get("/api/v1/qos/history?interface=eth0&limit=10")
    assert response.status_code == 200
    data = response.json()
    assert data["interface"] == "eth0"
    assert data["count"] >= 2
    assert len(data["history"]) >= 2
