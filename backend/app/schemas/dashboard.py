from typing import List, Optional
from pydantic import BaseModel
from app.schemas.qos_metrics import QoSSummary
from app.schemas.traffic import ProtocolDistribution
from app.schemas.alert import AlertResponse
from app.schemas.anomaly import AnomalyResponse


class DashboardSummary(BaseModel):
    network_status: str
    active_alerts_count: int
    unresolved_anomalies_count: int
    total_packets_recorded: int
    current_qos: Optional[QoSSummary] = None
    protocol_distribution: List[ProtocolDistribution] = []
    recent_alerts: List[AlertResponse] = []
    recent_anomalies: List[AnomalyResponse] = []
