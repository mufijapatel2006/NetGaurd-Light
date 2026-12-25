def test_dashboard_summary(client):
    response = client.get("/api/v1/dashboard/summary")
    assert response.status_code == 200
    data = response.json()
    assert "network_status" in data
    assert "active_alerts_count" in data
    assert "total_packets_recorded" in data
    assert "protocol_distribution" in data
    assert "current_qos" in data
    assert "recent_alerts" in data
    assert "recent_anomalies" in data
