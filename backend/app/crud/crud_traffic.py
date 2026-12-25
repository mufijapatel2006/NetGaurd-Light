import ipaddress
from datetime import datetime
from typing import List, Optional, Tuple, Union
from sqlalchemy.orm import Session
from sqlalchemy import select, func, desc, or_

from app.db.base import utc_now
from app.models.traffic import NetworkTraffic
from app.crud.crud_node import crud_node
from app.schemas.traffic import NetworkTrafficCreate, TrafficCreate, ProtocolDistribution


def _is_local_lab_ip(ip_str: str) -> bool:
    try:
        ip_obj = ipaddress.ip_address(ip_str)
        return ip_obj.is_private and not ip_obj.is_loopback and not ip_obj.is_multicast
    except ValueError:
        return False


def _build_traffic_model(obj_in: Union[NetworkTrafficCreate, TrafficCreate]) -> NetworkTraffic:
    if isinstance(obj_in, TrafficCreate):
        duration_sec = round((obj_in.flow_duration_ms or 1.0) / 1000.0, 4)
        byte_count = obj_in.packet_length
        packet_count = 1
        safe_dur = max(duration_sec, 0.001)
        return NetworkTraffic(
            timestamp=obj_in.timestamp or utc_now(),
            flow_id=f"{obj_in.src_ip}:{obj_in.src_port}->{obj_in.dst_ip}:{obj_in.dst_port}",
            src_ip=obj_in.src_ip,
            src_port=obj_in.src_port,
            dst_ip=obj_in.dst_ip,
            dst_port=obj_in.dst_port,
            protocol=obj_in.protocol.upper(),
            packet_count=packet_count,
            byte_count=byte_count,
            duration=duration_sec,
            bytes_per_second=round(byte_count / safe_dur, 2),
            packets_per_second=round(packet_count / safe_dur, 2),
            tcp_flags=obj_in.tcp_flags,
        )

    data = obj_in.model_dump()
    data["protocol"] = data["protocol"].upper()
    if not data.get("timestamp"):
        data["timestamp"] = utc_now()
    duration = data.get("duration", 0.0)
    bytes_count = data.get("byte_count", 0)
    packets_count = data.get("packet_count", 0)
    if duration > 0:
        if not data.get("bytes_per_second"):
            data["bytes_per_second"] = round(bytes_count / duration, 2)
        if not data.get("packets_per_second"):
            data["packets_per_second"] = round(packets_count / duration, 2)
    return NetworkTraffic(**data)


class CRUDTraffic:
    def get_by_id(self, db: Session, traffic_id: int) -> Optional[NetworkTraffic]:
        return db.get(NetworkTraffic, traffic_id)

    def create(
        self, db: Session, obj_in: Union[NetworkTrafficCreate, TrafficCreate]
    ) -> NetworkTraffic:
        db_obj = _build_traffic_model(obj_in)
        db.add(db_obj)
        if _is_local_lab_ip(db_obj.src_ip):
            crud_node.upsert_seen(db, db_obj.src_ip, commit=False)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def create_bulk(
        self, db: Session, records: List[Union[NetworkTrafficCreate, TrafficCreate]]
    ) -> List[NetworkTraffic]:
        db_objs = [_build_traffic_model(r) for r in records]
        seen_local_ips = {obj.src_ip for obj in db_objs if _is_local_lab_ip(obj.src_ip)}
        db.add_all(db_objs)
        for ip_addr in seen_local_ips:
            crud_node.upsert_seen(db, ip_addr, commit=False)
        db.commit()
        return db_objs

    def get_multi(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 50,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        ip: Optional[str] = None,
        protocol: Optional[str] = None,
    ) -> List[NetworkTraffic]:
        items, _ = self.get_multi_paginated(
            db,
            skip=skip,
            limit=limit,
            start_time=start_time,
            end_time=end_time,
            ip=ip,
            protocol=protocol,
        )
        return items

    def get_multi_paginated(
        self,
        db: Session,
        *,
        skip: int = 0,
        limit: int = 50,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        ip: Optional[str] = None,
        protocol: Optional[str] = None,
    ) -> Tuple[List[NetworkTraffic], int]:
        stmt = select(NetworkTraffic)
        count_stmt = select(func.count(NetworkTraffic.id))

        filters = []
        if start_time:
            filters.append(NetworkTraffic.timestamp >= start_time)
        if end_time:
            filters.append(NetworkTraffic.timestamp <= end_time)
        if ip:
            filters.append(or_(NetworkTraffic.src_ip == ip, NetworkTraffic.dst_ip == ip))
        if protocol:
            filters.append(NetworkTraffic.protocol == protocol.upper())

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        total = db.scalar(count_stmt) or 0
        items = list(
            db.scalars(
                stmt.order_by(desc(NetworkTraffic.timestamp)).offset(skip).limit(limit)
            ).all()
        )
        return items, total

    def get_protocol_distribution(self, db: Session) -> List[ProtocolDistribution]:
        """Calculate flow count, packet count, and byte share for each protocol."""
        total_bytes = (
            db.scalar(select(func.coalesce(func.sum(NetworkTraffic.byte_count), 0))) or 0
        )
        total_flows = db.scalar(select(func.count(NetworkTraffic.id))) or 0
        if total_flows == 0:
            return []

        stmt = (
            select(
                NetworkTraffic.protocol,
                func.count(NetworkTraffic.id).label("flow_count"),
                func.coalesce(func.sum(NetworkTraffic.packet_count), 0).label("packet_count"),
                func.coalesce(func.sum(NetworkTraffic.byte_count), 0).label("total_bytes"),
            )
            .group_by(NetworkTraffic.protocol)
            .order_by(desc("total_bytes"))
        )

        results = db.execute(stmt).all()
        distribution = []
        for row in results:
            proto_bytes = int(row.total_bytes or 0)
            flow_count = int(row.flow_count or 0)
            packet_count = int(row.packet_count or flow_count)
            pct = (
                round((proto_bytes / total_bytes) * 100, 2)
                if total_bytes > 0
                else round((flow_count / total_flows) * 100, 2)
            )
            distribution.append(
                ProtocolDistribution(
                    protocol=row.protocol,
                    packet_count=packet_count,
                    flow_count=flow_count,
                    total_bytes=proto_bytes,
                    percentage=pct,
                )
            )
        return distribution

    def get_top_talkers(self, db: Session, limit: int = 5) -> List[dict]:
        """Identify top source IP addresses generating highest traffic volume."""
        stmt = (
            select(
                NetworkTraffic.src_ip.label("ip_address"),
                func.count(NetworkTraffic.id).label("flow_count"),
                func.coalesce(func.sum(NetworkTraffic.byte_count), 0).label("total_bytes"),
            )
            .group_by(NetworkTraffic.src_ip)
            .order_by(desc("total_bytes"))
            .limit(limit)
        )
        results = db.execute(stmt).all()
        return [
            {
                "ip_address": r.ip_address,
                "flow_count": int(r.flow_count),
                "total_bytes": int(r.total_bytes or 0),
            }
            for r in results
        ]

    def count_total(self, db: Session) -> int:
        return db.scalar(select(func.count(NetworkTraffic.id))) or 0


crud_traffic = CRUDTraffic()
