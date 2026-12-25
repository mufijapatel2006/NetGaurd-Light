from typing import List, Optional, Dict, Any
from pydantic import BaseModel
from app.schemas.traffic import ProtocolDistribution


class TopTalker(BaseModel):
    ip_address: str
    flow_count: int
    total_bytes: int


class AlertSeverityCount(BaseModel):
    severity: str
    count: int


class DashboardOverviewStats(BaseModel):
    total_flows: int
    total_bytes_transferred: int
    active_nodes_count: int
    total_anomalies_detected: int
    unresolved_alerts_count: int
    critical_alerts_count: int
    average_latency_ms: float
    average_packet_loss_pct: float
    current_bandwidth_utilization_pct: float


class AuthLoginRequest(BaseModel):
    username: str
    password: str = ""


class AuthUser(BaseModel):
    username: str
    role: str


class AuthLoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: AuthUser


class FrontendOverviewResponse(BaseModel):
    status: str  # healthy | degraded | critical
    active_pcs: int
    total_pcs: int
    throughput_mbps: float
    bandwidth_cap_mbps: float
    avg_latency_ms: float
    packet_loss_pct: float
    jitter_ms: float
    active_alerts: int
    critical_alerts: int
    span_interface: str
    last_updated: str
    total_flows: int
    total_bytes_transferred: int
    protocol_distribution: List[ProtocolDistribution] = []
    top_talkers: List[TopTalker] = []


class EdgeHealthResponse(BaseModel):
    device_model: str
    os: str
    hostname: str
    uptime: str
    cpu_usage_pct: float
    cpu_cores: List[float]
    ram_used_gb: float
    ram_total_gb: float
    temp_celsius: float
    ml_inference_latency_ms: float
    capture_engine: str
    packets_per_sec: int
    dropped_packets_pct: float
    evaluation: Dict[str, float]
