from datetime import datetime
from typing import Optional, List, Dict, Any
from sqlalchemy import BigInteger, Integer, Float, Boolean, String, DateTime, ForeignKey, Index, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, utc_now

PK_BIGINT = BigInteger().with_variant(Integer, "sqlite")


class Anomaly(Base):
    """Anomalies detected by Machine Learning algorithms (primarily Isolation Forest)."""

    __tablename__ = "anomalies"

    id: Mapped[int] = mapped_column(PK_BIGINT, primary_key=True, autoincrement=True)
    traffic_id: Mapped[Optional[int]] = mapped_column(
        PK_BIGINT,
        ForeignKey("network_traffic.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, index=True, nullable=False
    )
    algorithm: Mapped[str] = mapped_column(String(50), default="IsolationForest", nullable=False)
    anomaly_score: Mapped[float] = mapped_column(Float, nullable=False)
    is_anomaly: Mapped[bool] = mapped_column(Boolean, default=True, index=True)

    feature_snapshot: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    anomaly_category: Mapped[str] = mapped_column(String(50), default="UNUSUAL_VOLUME")
    description: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="UNREVIEWED", index=True)

    traffic: Mapped[Optional["NetworkTraffic"]] = relationship(
        "NetworkTraffic", back_populates="anomalies"
    )
    alerts: Mapped[List["SecurityAlert"]] = relationship(
        "SecurityAlert",
        back_populates="anomaly",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        Index("idx_anomaly_time_cat", "detected_at", "anomaly_category"),
    )

    @property
    def timestamp(self) -> datetime:
        return self.detected_at

    @property
    def traffic_record_id(self) -> Optional[int]:
        return self.traffic_id


DetectedAnomaly = Anomaly
