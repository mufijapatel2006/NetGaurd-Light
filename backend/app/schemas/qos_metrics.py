from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict, Field


class QoSMetricBase(BaseModel):
    timestamp: Optional[datetime] = None
    node_ip: Optional[str] = None
    interface_name: Optional[str] = "eth0"
    throughput_mbps: float = Field(default=0.0, ge=0.0)
    bandwidth_utilization_pct: float = Field(default=0.0, ge=0.0, le=100.0)
    latency_ms: float = Field(default=0.0, ge=0.0)
    packet_loss_pct: float = Field(default=0.0, ge=0.0, le=100.0)
    jitter_ms: float = Field(default=0.0, ge=0.0)
    status: str = "OPTIMAL"


class QoSMetricCreate(QoSMetricBase):
    bandwidth_util_pct: Optional[float] = Field(default=None, ge=0.0, le=100.0)


class QoSMetricResponse(QoSMetricBase):
    id: int
    timestamp: datetime
    bandwidth_util_pct: float = 0.0

    model_config = ConfigDict(from_attributes=True)


class QoSHistoryPoint(BaseModel):
    timestamp: datetime
    throughput_mbps: float
    bandwidth_util_pct: float
    latency_ms: float
    packet_loss_pct: float
    jitter_ms: float


class QoSHistoryResponse(BaseModel):
    interface: str
    count: int
    history: List[QoSHistoryPoint]


class QoSSummary(BaseModel):
    current_throughput_mbps: float
    current_bandwidth_util_pct: float
    current_latency_ms: float
    current_packet_loss_pct: float
    current_jitter_ms: float
    network_health: str
    last_updated: Optional[datetime]
