from datetime import datetime
from typing import Optional, List
from sqlalchemy import BigInteger, Integer, Float, String, DateTime, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, utc_now

PK_BIGINT = BigInteger().with_variant(Integer, "sqlite")


class QoSMetric(Base):
    """Periodic Quality of Service (QoS) measurements: throughput, utilization, latency, loss, jitter."""

    __tablename__ = "qos_metrics"

    id: Mapped[int] = mapped_column(PK_BIGINT, primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, index=True, nullable=False
    )
    node_ip: Mapped[Optional[str]] = mapped_column(String(45), index=True, nullable=True)
    interface_name: Mapped[Optional[str]] = mapped_column(String(30), default="eth0")

    throughput_mbps: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    bandwidth_utilization_pct: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    latency_ms: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    packet_loss_pct: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    jitter_ms: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    status: Mapped[str] = mapped_column(String(20), default="OPTIMAL")

    alerts: Mapped[List["SecurityAlert"]] = relationship(
        "SecurityAlert",
        back_populates="qos_metric",
        lazy="selectin",
    )

    __table_args__ = (
        Index("idx_qos_time_status", "timestamp", "status"),
    )

    @property
    def bandwidth_util_pct(self) -> float:
        return self.bandwidth_utilization_pct


PerformanceMetric = QoSMetric
