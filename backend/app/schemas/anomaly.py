from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, ConfigDict, Field


class AnomalyBase(BaseModel):
    traffic_id: Optional[int] = None
    traffic_record_id: Optional[int] = None
    detected_at: Optional[datetime] = None
    timestamp: Optional[datetime] = None
    algorithm: str = Field(default="IsolationForest", examples=["Isolation Forest"])
    anomaly_score: float = Field(..., examples=[-0.62])
    is_anomaly: bool = True
    feature_snapshot: Optional[Dict[str, Any]] = None
    anomaly_category: str = "UNUSUAL_VOLUME"
    description: Optional[str] = None
    status: str = "UNREVIEWED"


class AnomalyCreate(AnomalyBase):
    pass


class AnomalyStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(UNREVIEWED|CONFIRMED|FALSE_POSITIVE)$")


class AnomalyResponse(AnomalyBase):
    id: int
    detected_at: datetime
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)


class PaginatedAnomalyResponse(BaseModel):
    total: int
    page: int
    limit: int
    items: List[AnomalyResponse]
