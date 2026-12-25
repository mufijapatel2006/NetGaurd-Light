def test_record_anomaly(client):
    payload = {
        "algorithm": "Isolation Forest",
        "anomaly_score": -0.72,
        "is_anomaly": True,
        "feature_snapshot": {
            "packet_rate": 1800,
            "syn_ratio": 0.98,
        },
        "description": "High rate of SYN packets without ACK completion",
    }
    response = client.post("/api/v1/anomalies", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["algorithm"] == "Isolation Forest"
    assert data["anomaly_score"] == -0.72
    assert data["is_anomaly"] is True
    assert "id" in data


def test_get_anomalies_list(client):
    response = client.get("/api/v1/anomalies?page=1&limit=10")
    assert response.status_code == 200
    data = response.json()
    assert "total" in data
    assert "items" in data
    assert data["total"] >= 1
    assert data["items"][0]["algorithm"] == "Isolation Forest"
