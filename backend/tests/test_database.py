import uuid
from app.crud import crud_node, crud_traffic, crud_qos, crud_anomaly, crud_alert, crud_stats
from app.schemas import (
    NetworkNodeCreate,
    NetworkTrafficCreate,
    QoSMetricCreate,
    AnomalyCreate,
    SecurityAlertCreate,
)
from app.main import (
    health_check,
    get_dashboard_overview,
    list_traffic,
    get_protocol_distribution,
    get_top_talkers,
    list_alerts,
)


def test_node_crud(db_session):
    random_ip = f"10.0.{uuid.uuid4().int % 250}.{uuid.uuid4().int % 250}"
    node_in = NetworkNodeCreate(
        ip_address=random_ip,
        mac_address="AA:BB:CC:DD:EE:99",
        hostname="test-lab-pc",
        node_type="LAB_PC",
        location="Lab 1 - Test Bench",
    )
    node = crud_node.create(db_session, node_in)
    assert node.id is not None
    assert node.ip_address == random_ip

    fetched = crud_node.get_by_ip(db_session, random_ip)
    assert fetched is not None
    assert fetched.hostname == "test-lab-pc"


def test_traffic_crud(db_session):
    src_ip = f"10.1.{uuid.uuid4().int % 250}.1"
    traffic_in = NetworkTrafficCreate(
        src_ip=src_ip,
        src_port=52341,
        dst_ip="8.8.8.8",
        dst_port=53,
        protocol="UDP",
        packet_count=2,
        byte_count=128,
        duration=0.05,
    )
    traffic = crud_traffic.create(db_session, traffic_in)
    assert traffic.id is not None
    assert traffic.bytes_per_second > 0
    assert traffic.packets_per_second > 0

    traffic_list = crud_traffic.get_multi(db_session, limit=10, ip=src_ip)
    assert len(traffic_list) >= 1


def test_qos_crud(db_session):
    node_ip = f"10.2.{uuid.uuid4().int % 250}.1"
    qos_in = QoSMetricCreate(
        node_ip=node_ip,
        throughput_mbps=45.2,
        bandwidth_utilization_pct=42.0,
        latency_ms=18.5,
        packet_loss_pct=0.0,
        jitter_ms=2.1,
    )
    metric = crud_qos.create(db_session, qos_in)
    assert metric.id is not None
    assert metric.status == "OPTIMAL"

    latest = crud_qos.get_latest(db_session, node_ip=node_ip)
    assert latest is not None
    assert latest.latency_ms == 18.5


def test_anomaly_and_alert_crud(db_session):
    anomaly_in = AnomalyCreate(
        algorithm="IsolationForest",
        anomaly_score=-0.52,
        is_anomaly=True,
        feature_snapshot={"packet_rate": 5000, "flag": "SYN"},
        anomaly_category="SYN_FLOOD",
        status="UNREVIEWED",
    )
    anomaly = crud_anomaly.create(db_session, anomaly_in)
    assert anomaly.id is not None
    assert anomaly.anomaly_score == -0.52

    alert_in = SecurityAlertCreate(
        anomaly_id=anomaly.id,
        alert_type="SYN_FLOOD_SUSPICION",
        severity="HIGH",
        title="SYN Flood Warning",
        description="Abnormal burst of SYN packets detected.",
        source_entity="10.0.0.1",
    )
    alert = crud_alert.create(db_session, alert_in)
    assert alert.id is not None
    assert alert.is_resolved is False

    resolved = crud_alert.resolve(db_session, alert.id, resolved_by="test-admin")
    assert resolved.is_resolved is True
    assert resolved.resolved_by == "test-admin"


def test_aggregations_and_fastapi_handlers(db_session):
    h = health_check(db_session)
    assert h["status"] == "healthy"
    assert h["database_status"] == "connected"

    overview = get_dashboard_overview(db_session)
    assert overview["total_flows"] >= 1
    assert overview["active_nodes_count"] >= 1

    protocols = get_protocol_distribution(db_session)
    assert isinstance(protocols, list)
    assert len(protocols) >= 1

    talkers = get_top_talkers(limit=5, db=db_session)
    assert isinstance(talkers, list)

    alerts = list_alerts(skip=0, limit=10, severity=None, is_resolved=None, db=db_session)
    assert isinstance(alerts, list)
