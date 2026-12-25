import sys
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.db.session import SessionLocal, engine
from app.db.base import Base
import app.models  # noqa: F401
from app.models.node import NetworkNode
from app.models.traffic import NetworkTraffic
from app.models.qos_metrics import QoSMetric
from app.models.anomaly import Anomaly
from app.models.alert import SecurityAlert


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def seed_database():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    print("=" * 60)
    print("Seeding Unified NetGuard-Lite Database...")
    print("=" * 60)

    try:
        if db.query(NetworkNode).count() > 0:
            print("Clearing existing records for clean seed...")
            db.query(SecurityAlert).delete()
            db.query(Anomaly).delete()
            db.query(QoSMetric).delete()
            db.query(NetworkTraffic).delete()
            db.query(NetworkNode).delete()
            db.commit()

        # 1. Seed Network Nodes (Computer Lab Devices)
        nodes_data = [
            {"ip_address": "192.168.1.1", "mac_address": "00:1A:2B:3C:4D:01", "hostname": "lab-gateway", "node_type": "GATEWAY", "location": "Server Rack"},
            {"ip_address": "192.168.1.5", "mac_address": "00:1A:2B:3C:4D:05", "hostname": "lab-file-server", "node_type": "SERVER", "location": "Server Rack"},
            {"ip_address": "192.168.1.10", "mac_address": "00:1A:2B:3C:4D:10", "hostname": "lab-pc-01", "node_type": "LAB_PC", "location": "Lab 1 - Row A"},
            {"ip_address": "192.168.1.11", "mac_address": "00:1A:2B:3C:4D:11", "hostname": "lab-pc-02", "node_type": "LAB_PC", "location": "Lab 1 - Row A"},
            {"ip_address": "192.168.1.12", "mac_address": "00:1A:2B:3C:4D:12", "hostname": "lab-pc-03", "node_type": "LAB_PC", "location": "Lab 1 - Row A"},
            {"ip_address": "192.168.1.15", "mac_address": "00:1A:2B:3C:4D:15", "hostname": "lab-pc-04", "node_type": "LAB_PC", "location": "Lab 1 - Row B"},
            {"ip_address": "192.168.1.20", "mac_address": "00:1A:2B:3C:4D:20", "hostname": "lab-pc-05", "node_type": "LAB_PC", "location": "Lab 1 - Row C"},
            {"ip_address": "192.168.1.50", "mac_address": "00:1A:2B:3C:4D:50", "hostname": "lab-printer-hp", "node_type": "PRINTER", "location": "Lab 1 - Staff Desk"},
        ]

        nodes = []
        for n in nodes_data:
            node = NetworkNode(**n, is_active=True, last_seen=utc_now())
            db.add(node)
            nodes.append(node)
        db.commit()
        print(f"[OK] Seeded {len(nodes)} Network Nodes.")

        # 2. Seed Network Traffic Flows
        now = utc_now()
        traffic_records = []
        common_destinations = [
            ("8.8.8.8", 53, "UDP"),
            ("1.1.1.1", 53, "UDP"),
            ("142.250.190.46", 443, "TCP"),
            ("151.101.1.140", 443, "TCP"),
            ("192.168.1.5", 80, "TCP"),
            ("192.168.1.5", 22, "TCP"),
            ("192.168.1.1", 0, "ICMP"),
        ]

        for i in range(140):
            ts = now - timedelta(minutes=random.randint(1, 120))
            src_node = random.choice(nodes[2:6])
            dst_ip, dst_port, proto = random.choice(common_destinations)
            bytes_c = random.randint(400, 45000) if proto != "ICMP" else 64
            packets_c = max(1, bytes_c // random.randint(64, 1500))
            dur = round(random.uniform(0.1, 4.5), 2)

            traffic_records.append(
                NetworkTraffic(
                    timestamp=ts,
                    flow_id=f"flow_{src_node.ip_address}_{dst_ip}_{i}",
                    src_ip=src_node.ip_address,
                    src_port=random.randint(49152, 65535) if proto != "ICMP" else None,
                    dst_ip=dst_ip,
                    dst_port=dst_port if proto != "ICMP" else None,
                    protocol=proto,
                    packet_count=packets_c,
                    byte_count=bytes_c,
                    duration=dur,
                    bytes_per_second=round(bytes_c / max(dur, 0.01), 2),
                    packets_per_second=round(packets_c / max(dur, 0.01), 2),
                    tcp_flags="ACK,PSH" if proto == "TCP" else None,
                )
            )

        attacker_ip = "192.168.1.20"
        scan_ports = [21, 22, 23, 25, 53, 80, 110, 135, 139, 443, 445, 1433, 3306, 3389, 8080]
        attack_traffics = []
        for port in scan_ports:
            ts = now - timedelta(minutes=random.randint(4, 14))
            scan_t = NetworkTraffic(
                timestamp=ts,
                flow_id=f"scan_{attacker_ip}_192.168.1.5_{port}",
                src_ip=attacker_ip,
                src_port=random.randint(50000, 60000),
                dst_ip="192.168.1.5",
                dst_port=port,
                protocol="TCP",
                packet_count=1,
                byte_count=60,
                duration=0.01,
                bytes_per_second=6000.0,
                packets_per_second=100.0,
                tcp_flags="SYN",
            )
            traffic_records.append(scan_t)
            attack_traffics.append(scan_t)

        db.add_all(traffic_records)
        db.commit()
        print(f"[OK] Seeded {len(traffic_records)} Network Traffic Flows.")

        # 3. Seed QoS Metrics
        qos_metrics = []
        for m in range(48):
            ts = now - timedelta(minutes=m * 15)
            if 3 <= m <= 5:
                throughput = round(random.uniform(90.0, 98.0), 2)
                bandwidth_util = round(random.uniform(88.0, 97.5), 1)
                latency = round(random.uniform(95.0, 180.0), 1)
                loss = round(random.uniform(8.5, 16.0), 2)
                jitter = round(random.uniform(35.0, 62.0), 1)
                q_status = "CRITICAL" if loss > 12.0 else "DEGRADED"
            else:
                throughput = round(random.uniform(125.0, 195.0), 2)
                bandwidth_util = round(random.uniform(20.0, 55.0), 1)
                latency = round(random.uniform(10.0, 24.0), 1)
                loss = round(random.uniform(0.0, 0.4), 2)
                jitter = round(random.uniform(1.2, 4.5), 1)
                q_status = "OPTIMAL"

            qos_metrics.append(
                QoSMetric(
                    timestamp=ts,
                    node_ip="192.168.1.1",
                    interface_name="eth0",
                    throughput_mbps=throughput,
                    bandwidth_utilization_pct=bandwidth_util,
                    latency_ms=latency,
                    packet_loss_pct=loss,
                    jitter_ms=jitter,
                    status=q_status,
                )
            )
        db.add_all(qos_metrics)
        db.commit()
        print(f"[OK] Seeded {len(qos_metrics)} QoS Metrics.")

        # 4. Seed Isolation Forest Anomalies
        anomalies = []
        for scan_t in attack_traffics[:6]:
            anomalies.append(
                Anomaly(
                    traffic_id=scan_t.id,
                    detected_at=scan_t.timestamp + timedelta(seconds=1),
                    algorithm="IsolationForest_v1.2",
                    anomaly_score=round(random.uniform(-0.68, -0.45), 4),
                    is_anomaly=True,
                    feature_snapshot={
                        "src_ip": scan_t.src_ip,
                        "dst_ip": scan_t.dst_ip,
                        "packets_per_sec": scan_t.packets_per_second,
                        "dst_port": scan_t.dst_port,
                        "syn_ratio": 1.0,
                        "model_confidence": 0.96,
                    },
                    anomaly_category="PORT_SCAN",
                    description="Sequential TCP SYN probes detected across multiple destination ports.",
                    status="CONFIRMED",
                )
            )

        vol_anomaly = Anomaly(
            traffic_id=traffic_records[0].id,
            detected_at=now - timedelta(minutes=35),
            algorithm="IsolationForest_v1.2",
            anomaly_score=-0.412,
            is_anomaly=True,
            feature_snapshot={"src_ip": "192.168.1.12", "byte_rate": 850000, "protocol": "UDP", "model_confidence": 0.89},
            anomaly_category="TRAFFIC_SPIKE",
            description="Sustained outbound UDP bandwidth spike above normal baseline.",
            status="UNREVIEWED",
        )
        anomalies.append(vol_anomaly)
        db.add_all(anomalies)
        db.commit()
        print(f"[OK] Seeded {len(anomalies)} ML Anomalies.")

        # 5. Seed Security Alerts
        alerts = [
            SecurityAlert(
                anomaly_id=anomalies[0].id,
                created_at=now - timedelta(minutes=10),
                alert_type="PORT_SCAN_ATTACK",
                severity="CRITICAL",
                title="Port Scan (SYN Sweep)",
                description="Host 192.168.1.20 sequentially sent TCP SYN probes to 15 ports on file server 192.168.1.5.",
                source_entity="192.168.1.20 (lab-pc-05)",
                src_ip="192.168.1.20",
                dst_ip="192.168.1.5",
                src_port=51822,
                dst_port=22,
                protocol="TCP",
                confidence_score=0.96,
                flow_packets=1420,
                flow_bytes=85200,
                model_name="IsolationForest-v1.2",
                status="NEW",
                is_resolved=False,
            ),
            SecurityAlert(
                anomaly_id=vol_anomaly.id,
                created_at=now - timedelta(minutes=32),
                alert_type="TRAFFIC_SPIKE",
                severity="HIGH",
                title="Sustained Bandwidth Spike",
                description="Sudden surge in outbound UDP traffic rate above normal baseline threshold.",
                source_entity="192.168.1.12 (lab-pc-03)",
                src_ip="192.168.1.12",
                dst_ip="142.250.190.46",
                src_port=44312,
                dst_port=443,
                protocol="UDP",
                confidence_score=0.89,
                flow_packets=9840,
                flow_bytes=14280400,
                model_name="IsolationForest-v1.2",
                status="NEW",
                is_resolved=False,
            ),
            SecurityAlert(
                qos_metric_id=qos_metrics[3].id,
                created_at=now - timedelta(hours=1),
                alert_type="HIGH_PACKET_LOSS",
                severity="MEDIUM",
                title="Lab Gateway Latency & Packet Loss Spike",
                description="QoS monitor recorded elevated packet loss and latency spike on eth0 (Gateway 192.168.1.1).",
                source_entity="192.168.1.1 (lab-gateway)",
                src_ip="192.168.1.1",
                dst_ip="8.8.8.8",
                src_port=0,
                dst_port=53,
                protocol="ICMP",
                confidence_score=0.82,
                flow_packets=610,
                flow_bytes=48800,
                model_name="QoSProbe-v1.0",
                status="ACKNOWLEDGED",
                is_resolved=False,
            ),
        ]
        db.add_all(alerts)
        db.commit()
        print(f"[OK] Seeded {len(alerts)} Security & QoS Alerts.")
        print("=" * 60)
    except Exception as exc:
        db.rollback()
        print(f"Error seeding database: {exc}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
