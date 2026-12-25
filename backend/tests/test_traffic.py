def test_ingest_single_traffic(client):
    payload = {
        "src_ip": "192.168.1.50",
        "dst_ip": "142.250.190.46",
        "src_port": 51234,
        "dst_port": 443,
        "protocol": "TCP",
        "packet_length": 1420,
        "tcp_flags": "ACK",
        "flow_duration_ms": 12.5,
    }
    response = client.post("/api/v1/traffic/ingest", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["src_ip"] == "192.168.1.50"
    assert data["protocol"] == "TCP"
    assert "id" in data


def test_ingest_bulk_traffic(client):
    payload = {
        "records": [
            {
                "src_ip": "192.168.1.51",
                "dst_ip": "8.8.8.8",
                "src_port": 53000,
                "dst_port": 53,
                "protocol": "UDP",
                "packet_length": 64,
            },
            {
                "src_ip": "192.168.1.52",
                "dst_ip": "192.168.1.1",
                "src_port": None,
                "dst_port": None,
                "protocol": "ICMP",
                "packet_length": 84,
            },
        ]
    }
    response = client.post("/api/v1/traffic/ingest/bulk", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "success"
    assert data["ingested_count"] == 2


def test_get_traffic_logs(client):
    response = client.get("/api/v1/traffic?page=1&limit=10")
    assert response.status_code == 200
    data = response.json()
    assert "total" in data
    assert "items" in data
    assert data["total"] >= 3
    assert len(data["items"]) >= 3


def test_get_traffic_filter_by_protocol(client):
    response = client.get("/api/v1/traffic?protocol=UDP")
    assert response.status_code == 200
    data = response.json()
    for item in data["items"]:
        assert item["protocol"] == "UDP"


def test_get_protocol_distribution(client):
    response = client.get("/api/v1/traffic/protocol-distribution")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    protocols = [p["protocol"] for p in data]
    assert "TCP" in protocols or "UDP" in protocols
