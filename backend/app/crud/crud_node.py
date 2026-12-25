from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import select, func

from app.db.base import utc_now
from app.models.node import NetworkNode
from app.schemas.node import NetworkNodeCreate, NetworkNodeUpdate


class CRUDNode:
    def get_by_id(self, db: Session, node_id: int) -> Optional[NetworkNode]:
        return db.get(NetworkNode, node_id)

    def get_by_ip(self, db: Session, ip_address: str) -> Optional[NetworkNode]:
        stmt = select(NetworkNode).where(NetworkNode.ip_address == ip_address)
        return db.scalars(stmt).first()

    def get_multi(
        self, db: Session, skip: int = 0, limit: int = 100, active_only: bool = False
    ) -> List[NetworkNode]:
        stmt = select(NetworkNode)
        if active_only:
            stmt = stmt.where(NetworkNode.is_active.is_(True))
        stmt = stmt.offset(skip).limit(limit)
        return list(db.scalars(stmt).all())

    def count_all(self, db: Session, active_only: bool = False) -> int:
        stmt = select(func.count(NetworkNode.id))
        if active_only:
            stmt = stmt.where(NetworkNode.is_active.is_(True))
        return db.scalar(stmt) or 0

    def create(self, db: Session, obj_in: NetworkNodeCreate) -> NetworkNode:
        db_obj = NetworkNode(**obj_in.model_dump())
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def upsert_seen(
        self,
        db: Session,
        ip_address: str,
        mac_address: Optional[str] = None,
        hostname: Optional[str] = None,
        commit: bool = True,
    ) -> NetworkNode:
        """Update last_seen or register a newly observed lab node."""
        node = self.get_by_ip(db, ip_address)
        if node:
            node.last_seen = utc_now()
            node.is_active = True
            if mac_address and not node.mac_address:
                node.mac_address = mac_address
            if hostname and not node.hostname:
                node.hostname = hostname
        else:
            node = NetworkNode(
                ip_address=ip_address,
                mac_address=mac_address,
                hostname=hostname or f"node-{ip_address.replace('.', '-')}",
                last_seen=utc_now(),
                is_active=True,
            )
            db.add(node)
        if commit:
            db.commit()
            db.refresh(node)
        return node

    def update(
        self, db: Session, db_obj: NetworkNode, obj_in: NetworkNodeUpdate
    ) -> NetworkNode:
        update_data = obj_in.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_obj, field, value)
        db.commit()
        db.refresh(db_obj)
        return db_obj


crud_node = CRUDNode()
