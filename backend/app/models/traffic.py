from datetime import datetime
from typing import Optional, List
from sqlalchemy import BigInteger, Integer, String, Float, DateTime, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, utc_now

PK_BIGINT = BigInteger().with_variant(Integer, "sqlite")


class NetworkTraffic(Base):
    """Flow-level network traffic records extracted from mirrored SPAN traffic or live sniffer."""

    __tablename__ = "network_traffic"

    id: Mapped[int] = mapped_column(PK_BIGINT, primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, index=True, nullable=False
    )
    flow_id: Mapped[Optional[str]] = mapped_column(String(64), index=True, nullable=True)
    src_ip: Mapped[str] = mapped_column(String(45), index=True, nullable=False)
    src_port: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    dst_ip: Mapped[str] = mapped_column(String(45), index=True, nullable=False)
    dst_port: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    protocol: Mapped[str] = mapped_column(String(10), index=True, nullable=False)

    packet_count: Mapped[int] = mapped_column(BigInteger, default=1, nullable=False)
    byte_count: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    duration: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    bytes_per_second: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    packets_per_second: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    tcp_flags: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)

    anomalies: Mapped[List["Anomaly"]] = relationship(
        "Anomaly",
        back_populates="traffic",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        Index("idx_traffic_src_dst", "src_ip", "dst_ip"),
        Index("idx_traffic_time_proto", "timestamp", "protocol"),
    )

    @property
    def packet_length(self) -> int:
        return self.byte_count

    @property
    def flow_duration_ms(self) -> float:
        return round(self.duration * 1000.0, 2)


NetworkTrafficRecord = NetworkTraffic
