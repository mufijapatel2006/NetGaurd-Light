from datetime import datetime
from typing import List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import select, func, desc

from app.db.base import utc_now
from app.models.anomaly import Anomaly
from app.schemas.anomaly import AnomalyCreate


class CRUDAnomaly:
    def get_by_id(self, db: Session, anomaly_id: int) -> Optional[Anomaly]:
        return db.get(Anomaly, anomaly_id)

    def create(self, db: Session, obj_in: AnomalyCreate) -> Anomaly:
        data = obj_in.model_dump()
        # Normalize dual-naming compatibility fields
        traffic_record_id = data.pop("traffic_record_id", None)
        if not data.get("traffic_id") and traffic_record_id is not None:
            data["traffic_id"] = traffic_record_id

        ts_alias = data.pop("timestamp", None)
        if not data.get("detected_at"):
            data["detected_at"] = ts_alias or utc_now()

        db_obj = Anomaly(**data)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def update_status(
        self, db: Session, anomaly_id: int, new_status: str
    ) -> Optional[Anomaly]:
        anomaly = self.get_by_id(db, anomaly_id)
        if anomaly:
            anomaly.status = new_status.upper()
            db.commit()
            db.refresh(anomaly)
        return anomaly

    def get_multi(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 50,
        status: Optional[str] = None,
        category: Optional[str] = None,
        is_anomaly: Optional[bool] = None,
        algorithm: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> List[Anomaly]:
        items, _ = self.get_multi_paginated(
            db,
            skip=skip,
            limit=limit,
            status=status,
            category=category,
            is_anomaly=is_anomaly,
            algorithm=algorithm,
            start_time=start_time,
            end_time=end_time,
        )
        return items

    def get_multi_paginated(
        self,
        db: Session,
        *,
        skip: int = 0,
        limit: int = 50,
        status: Optional[str] = None,
        category: Optional[str] = None,
        is_anomaly: Optional[bool] = None,
        algorithm: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> Tuple[List[Anomaly], int]:
        stmt = select(Anomaly)
        count_stmt = select(func.count(Anomaly.id))

        filters = []
        if status:
            filters.append(Anomaly.status == status.upper())
        if category:
            filters.append(Anomaly.anomaly_category == category.upper())
        if is_anomaly is not None:
            filters.append(Anomaly.is_anomaly == is_anomaly)
        if algorithm:
            filters.append(Anomaly.algorithm == algorithm)
        if start_time:
            filters.append(Anomaly.detected_at >= start_time)
        if end_time:
            filters.append(Anomaly.detected_at <= end_time)

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        total = db.scalar(count_stmt) or 0
        items = list(
            db.scalars(
                stmt.order_by(desc(Anomaly.detected_at)).offset(skip).limit(limit)
            ).all()
        )
        return items, total

    def get_recent(self, db: Session, *, limit: int = 5) -> List[Anomaly]:
        return list(
            db.scalars(
                select(Anomaly)
                .where(Anomaly.is_anomaly.is_(True))
                .order_by(desc(Anomaly.detected_at))
                .limit(limit)
            ).all()
        )

    def count_total(self, db: Session) -> int:
        return (
            db.scalar(
                select(func.count(Anomaly.id)).where(Anomaly.is_anomaly.is_(True))
            )
            or 0
        )


crud_anomaly = CRUDAnomaly()
