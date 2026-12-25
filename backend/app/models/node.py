from datetime import datetime
from typing import Optional
from sqlalchemy import String, Boolean, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, utc_now


class NetworkNode(Base):
    """Represents an institutional or lab network device/host (Lab PC, Gateway, Server, etc.)."""

    __tablename__ = "network_nodes"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    ip_address: Mapped[str] = mapped_column(String(45), unique=True, index=True, nullable=False)
    mac_address: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    hostname: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    node_type: Mapped[str] = mapped_column(String(50), default="LAB_PC")
    location: Mapped[Optional[str]] = mapped_column(String(100), default="Lab 1")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:
        return f"<NetworkNode(id={self.id}, ip={self.ip_address}, type={self.node_type})>"
