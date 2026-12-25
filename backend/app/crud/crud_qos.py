from datetime import datetime
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import select, desc

from app.db.base import utc_now
from app.models.qos_metrics import QoSMetric
from app.schemas.qos_metrics import (
    QoSMetricCreate,
    QoSHistoryPoint,
    QoSHistoryResponse,
    QoSSummary,
)


class CRUDQoS:
    def create(self, db: Session, obj_in: QoSMetricCreate) -> QoSMetric:
        data = obj_in.model_dump()
        # Accept either bandwidth_utilization_pct or legacy bandwidth_util_pct
        util_alias = data.pop("bandwidth_util_pct", None)
        if util_alias is not None and not data.get("bandwidth_utilization_pct"):
            data["bandwidth_utilization_pct"] = util_alias

        if not data.get("timestamp"):
            data["timestamp"] = utc_now()

        latency = data.get("latency_ms", 0.0)
        loss = data.get("packet_loss_pct", 0.0)
        jitter = data.get("jitter_ms", 0.0)

        if loss > 15.0 or latency > 150.0 or jitter > 50.0:
            data["status"] = "CRITICAL"
        elif loss > 5.0 or latency > 80.0 or jitter > 25.0:
            data["status"] = "DEGRADED"
        elif latency > 40.0:
            data["status"] = "GOOD"
        else:
            data["status"] = "OPTIMAL"

        db_obj = QoSMetric(**data)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def get_latest(
        self, db: Session, node_ip: Optional[str] = None, interface: Optional[str] = None
    ) -> Optional[QoSMetric]:
        stmt = select(QoSMetric)
        if node_ip:
            stmt = stmt.where(QoSMetric.node_ip == node_ip)
        if interface:
            stmt = stmt.where(QoSMetric.interface_name == interface)
        stmt = stmt.order_by(desc(QoSMetric.timestamp)).limit(1)
        return db.scalars(stmt).first()

    def get_history(
        self,
        db: Session,
        limit: int = 100,
        start_time: Optional[datetime] = None,
        node_ip: Optional[str] = None,
        interface: Optional[str] = None,
    ) -> List[QoSMetric]:
        stmt = select(QoSMetric)
        if start_time:
            stmt = stmt.where(QoSMetric.timestamp >= start_time)
        if node_ip:
            stmt = stmt.where(QoSMetric.node_ip == node_ip)
        if interface:
            stmt = stmt.where(QoSMetric.interface_name == interface)
        stmt = stmt.order_by(desc(QoSMetric.timestamp)).limit(limit)
        results = list(db.scalars(stmt).all())
        results.reverse()
        return results

    def get_history_response(
        self,
        db: Session,
        *,
        interface: Optional[str] = "eth0",
        limit: int = 60,
    ) -> QoSHistoryResponse:
        records = self.get_history(db, limit=limit, interface=interface)
        data_points = [
            QoSHistoryPoint(
                timestamp=r.timestamp,
                throughput_mbps=r.throughput_mbps,
                bandwidth_util_pct=r.bandwidth_utilization_pct,
                latency_ms=r.latency_ms,
                packet_loss_pct=r.packet_loss_pct,
                jitter_ms=r.jitter_ms,
            )
            for r in records
        ]
        return QoSHistoryResponse(
            interface=interface or "all",
            count=len(data_points),
            history=data_points,
        )

    def get_summary(
        self, db: Session, *, interface: Optional[str] = "eth0"
    ) -> QoSSummary:
        latest = self.get_latest(db, interface=interface) or self.get_latest(db)
        if not latest:
            return QoSSummary(
                current_throughput_mbps=0.0,
                current_bandwidth_util_pct=0.0,
                current_latency_ms=0.0,
                current_packet_loss_pct=0.0,
                current_jitter_ms=0.0,
                network_health="NO_DATA",
                last_updated=None,
            )

        if latest.packet_loss_pct > 15.0 or latest.latency_ms > 200.0:
            health = "POOR"
        elif latest.packet_loss_pct > 5.0 or latest.latency_ms > 80.0:
            health = "DEGRADED"
        elif latest.latency_ms > 40.0 or latest.bandwidth_utilization_pct > 80.0:
            health = "GOOD"
        else:
            health = "EXCELLENT"

        return QoSSummary(
            current_throughput_mbps=latest.throughput_mbps,
            current_bandwidth_util_pct=latest.bandwidth_utilization_pct,
            current_latency_ms=latest.latency_ms,
            current_packet_loss_pct=latest.packet_loss_pct,
            current_jitter_ms=latest.jitter_ms,
            network_health=health,
            last_updated=latest.timestamp,
        )


crud_qos = CRUDQoS()
