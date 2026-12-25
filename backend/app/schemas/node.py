from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class NetworkNodeBase(BaseModel):
    ip_address: str
    mac_address: Optional[str] = None
    hostname: Optional[str] = None
    node_type: str = "LAB_PC"
    location: Optional[str] = "Lab 1"
    is_active: bool = True
    description: Optional[str] = None


class NetworkNodeCreate(NetworkNodeBase):
    pass


class NetworkNodeUpdate(BaseModel):
    hostname: Optional[str] = None
    node_type: Optional[str] = None
    location: Optional[str] = None
    is_active: Optional[bool] = None
    description: Optional[str] = None


class NetworkNodeResponse(NetworkNodeBase):
    id: int
    last_seen: datetime

    model_config = ConfigDict(from_attributes=True)
