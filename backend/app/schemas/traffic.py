from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict, Field


class NetworkTrafficBase(BaseModel):
    timestamp: Optional[datetime] = None
    flow_id: Optional[str] = None
    src_ip: str
    src_port: Optional[int] = Field(None, ge=0, le=65535)
    dst_ip: str
    dst_port: Optional[int] = Field(None, ge=0, le=65535)
    protocol: str
    packet_count: int = Field(default=1, ge=0)
    byte_count: int = Field(default=0, ge=0)
    duration: float = Field(default=0.0, ge=0.0)
    bytes_per_second: float = Field(default=0.0, ge=0.0)
    packets_per_second: float = Field(default=0.0, ge=0.0)
    tcp_flags: Optional[str] = None


class NetworkTrafficCreate(NetworkTrafficBase):
    pass


class NetworkTrafficBulkCreate(BaseModel):
    records: List[NetworkTrafficCreate]


class NetworkTrafficResponse(NetworkTrafficBase):
    id: int
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)


# V1 Collector-compatible schemas
class TrafficBase(BaseModel):
    src_ip: str = Field(..., examples=["192.168.1.105"])
    dst_ip: str = Field(..., examples=["192.168.1.1"])
    src_port: Optional[int] = Field(None, examples=[54321])
    dst_port: Optional[int] = Field(None, examples=[80])
    protocol: str = Field(..., examples=["TCP"])
    packet_length: int = Field(..., ge=0, examples=[1500])
    tcp_flags: Optional[str] = Field(None, examples=["SYN"])
    flow_duration_ms: Optional[float] = Field(None, examples=[45.2])


class TrafficCreate(TrafficBase):
    timestamp: Optional[datetime] = None


class TrafficBulkCreate(BaseModel):
    records: List[TrafficCreate]


class TrafficResponse(TrafficBase):
    id: int
    timestamp: datetime
    packet_count: int = 1
    byte_count: int = 0

    model_config = ConfigDict(from_attributes=True)


class ProtocolDistribution(BaseModel):
    protocol: str
    packet_count: int = 0
    flow_count: int = 0
    total_bytes: int
    percentage: float


class PaginatedTrafficResponse(BaseModel):
    total: int
    page: int
    limit: int
    items: List[TrafficResponse]
