from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict, Field


class SecurityAlertBase(BaseModel):
    anomaly_id: Optional[int] = None
    qos_metric_id: Optional[int] = None
    alert_type: str = Field(..., examples=["PORT_SCAN"])
    severity: str = Field(default="MEDIUM", examples=["HIGH"])
    title: str = Field(..., examples=["Potential TCP Port Scan"])
    description: Optional[str] = ""
    source_entity: Optional[str] = None
    src_ip: Optional[str] = None
    dst_ip: Optional[str] = None
    src_port: Optional[int] = None
    dst_port: Optional[int] = None
    protocol: Optional[str] = None
    confidence_score: Optional[float] = None
    flow_packets: Optional[int] = None
    flow_bytes: Optional[int] = None
    model_name: Optional[str] = "IsolationForest-v1.2"


class SecurityAlertCreate(SecurityAlertBase):
    timestamp: Optional[datetime] = None
    status: Optional[str] = "NEW"


AlertCreate = SecurityAlertCreate


class SecurityAlertResolve(BaseModel):
    resolved_by: str = "Administrator"


class AlertUpdate(BaseModel):
    status: str = Field(..., examples=["ACKNOWLEDGED"])
    resolved_by: Optional[str] = "Administrator"


class SecurityAlertResponse(SecurityAlertBase):
    id: int
    created_at: datetime
    timestamp: datetime
    status: str
    is_resolved: bool
    resolved_at: Optional[datetime] = None
    resolved_by: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


AlertResponse = SecurityAlertResponse


class AlertStats(BaseModel):
    total_alerts: int
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int
    new_count: int
    acknowledged_count: int
    resolved_count: int


class PaginatedAlertResponse(BaseModel):
    total: int
    page: int
    limit: int
    items: List[SecurityAlertResponse]
