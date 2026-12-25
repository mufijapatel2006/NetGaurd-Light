from datetime import datetime
from typing import Optional
from sqlalchemy import BigInteger, Integer, Float, String, DateTime, ForeignKey, Index, Boolean, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, utc_now

PK_BIGINT = BigInteger().with_variant(Integer, "sqlite")


class SecurityAlert(Base):
    """Actionable security and QoS alerts for network administrators."""

    __tablename__ = "security_alerts"

    id: Mapped[int] = mapped_column(PK_BIGINT, primary_key=True, autoincrement=True)
    anomaly_id: Mapped[Optional[int]] = mapped_column(
        PK_BIGINT,
        ForeignKey("anomalies.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    qos_metric_id: Mapped[Optional[int]] = mapped_column(
        PK_BIGINT,
        ForeignKey("qos_metrics.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, index=True, nullable=False
    )
    alert_type: Mapped[str] = mapped_column(String(50), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    source_entity: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # Forensic flow context for dashboard alert detail drawer
    src_ip: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    dst_ip: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    src_port: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    dst_port: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    protocol: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    confidence_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    flow_packets: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    flow_bytes: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    model_name: Mapped[Optional[str]] = mapped_column(String(64), default="IsolationForest-v1.2")

    status: Mapped[str] = mapped_column(String(20), default="NEW", index=True, nullable=False)
    is_resolved: Mapped[bool] = mapped_column(Boolean, default=False, index=True, nullable=False)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    anomaly: Mapped[Optional["Anomaly"]] = relationship(
        "Anomaly", back_populates="alerts"
    )
    qos_metric: Mapped[Optional["QoSMetric"]] = relationship(
        "QoSMetric", back_populates="alerts"
    )

    __table_args__ = (
        Index("idx_alert_severity_resolved", "severity", "is_resolved"),
        Index("idx_alert_created_resolved", "created_at", "is_resolved"),
    )

    @property
    def timestamp(self) -> datetime:
        return self.created_at
