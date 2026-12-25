from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy import select, func

from app.models.traffic import NetworkTraffic
from app.models.node import NetworkNode
from app.models.anomaly import Anomaly
from app.models.alert import SecurityAlert
from app.crud.crud_qos import crud_qos
from app.crud.crud_traffic import crud_traffic


class CRUDStats:
    def get_dashboard_overview(self, db: Session) -> dict:
        """Overview metrics for Domain 3 /api/dashboard/overview endpoint."""
        total_flows = db.scalar(select(func.count(NetworkTraffic.id))) or 0
        total_bytes = (
            db.scalar(select(func.coalesce(func.sum(NetworkTraffic.byte_count), 0))) or 0
        )
        active_nodes = (
            db.scalar(
                select(func.count(NetworkNode.id)).where(NetworkNode.is_active.is_(True))
            )
            or 0
        )
        total_anomalies = db.scalar(select(func.count(Anomaly.id))) or 0
        unresolved_alerts = (
            db.scalar(
                select(func.count(SecurityAlert.id)).where(
                    SecurityAlert.is_resolved.is_(False)
                )
            )
            or 0
        )
        critical_alerts = (
            db.scalar(
                select(func.count(SecurityAlert.id)).where(
                    SecurityAlert.is_resolved.is_(False),
                    SecurityAlert.severity == "CRITICAL",
                )
            )
            or 0
        )

        latest_qos = crud_qos.get_latest(db)
        avg_latency = latest_qos.latency_ms if latest_qos else 0.0
        avg_loss = latest_qos.packet_loss_pct if latest_qos else 0.0
        bandwidth_util = latest_qos.bandwidth_utilization_pct if latest_qos else 0.0

        return {
            "total_flows": total_flows,
            "total_bytes_transferred": total_bytes,
            "active_nodes_count": active_nodes,
            "total_anomalies_detected": total_anomalies,
            "unresolved_alerts_count": unresolved_alerts,
            "critical_alerts_count": critical_alerts,
            "average_latency_ms": round(avg_latency, 2),
            "average_packet_loss_pct": round(avg_loss, 2),
            "current_bandwidth_utilization_pct": round(bandwidth_util, 2),
        }

    def get_frontend_overview(self, db: Session) -> dict:
        """Unified overview payload matching the React dashboard /api/overview contract."""
        base = self.get_dashboard_overview(db)
        total_nodes = db.scalar(select(func.count(NetworkNode.id))) or 0
        latest_qos = crud_qos.get_latest(db)

        throughput_mbps = round(latest_qos.throughput_mbps, 2) if latest_qos else 0.0
        latency_ms = round(latest_qos.latency_ms, 2) if latest_qos else 0.0
        packet_loss_pct = round(latest_qos.packet_loss_pct, 2) if latest_qos else 0.0
        jitter_ms = round(latest_qos.jitter_ms, 2) if latest_qos else 0.0
        interface_name = (
            f"{latest_qos.interface_name} (SPAN Mirror)"
            if latest_qos and latest_qos.interface_name
            else "eth0 (SPAN Mirror)"
        )

        if base["critical_alerts_count"] > 0 or packet_loss_pct > 10.0:
            health_status = "critical"
        elif base["unresolved_alerts_count"] > 0 or latency_ms > 80.0:
            health_status = "degraded"
        else:
            health_status = "healthy"

        return {
            "status": health_status,
            "active_pcs": base["active_nodes_count"],
            "total_pcs": total_nodes,
            "throughput_mbps": throughput_mbps,
            "bandwidth_cap_mbps": 1000.0,
            "avg_latency_ms": latency_ms,
            "packet_loss_pct": packet_loss_pct,
            "jitter_ms": jitter_ms,
            "active_alerts": base["unresolved_alerts_count"],
            "critical_alerts": base["critical_alerts_count"],
            "span_interface": interface_name,
            "last_updated": datetime.now(timezone.utc).isoformat(),
            "total_flows": base["total_flows"],
            "total_bytes_transferred": base["total_bytes_transferred"],
            "protocol_distribution": crud_traffic.get_protocol_distribution(db),
            "top_talkers": crud_traffic.get_top_talkers(db, limit=5),
        }


crud_stats = CRUDStats()
