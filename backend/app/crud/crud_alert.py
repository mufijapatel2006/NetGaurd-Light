from datetime import datetime
from typing import List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import select, func, desc

from app.db.base import utc_now
from app.models.alert import SecurityAlert
from app.schemas.alert import SecurityAlertCreate, AlertStats


class CRUDAlert:
    def get_by_id(self, db: Session, alert_id: int) -> Optional[SecurityAlert]:
        return db.get(SecurityAlert, alert_id)

    def create(self, db: Session, obj_in: SecurityAlertCreate) -> SecurityAlert:
        data = obj_in.model_dump()
        ts_alias = data.pop("timestamp", None)
        created_at = ts_alias or utc_now()

        raw_status = (data.get("status") or "NEW").upper()
        is_resolved = raw_status in ("RESOLVED", "FALSE_POSITIVE")

        db_obj = SecurityAlert(
            anomaly_id=data.get("anomaly_id"),
            qos_metric_id=data.get("qos_metric_id"),
            created_at=created_at,
            alert_type=data["alert_type"].upper(),
            severity=data.get("severity", "MEDIUM").upper(),
            title=data["title"],
            description=data.get("description") or "",
            source_entity=data.get("source_entity"),
            src_ip=data.get("src_ip"),
            dst_ip=data.get("dst_ip"),
            src_port=data.get("src_port"),
            dst_port=data.get("dst_port"),
            protocol=data.get("protocol"),
            confidence_score=data.get("confidence_score"),
            flow_packets=data.get("flow_packets"),
            flow_bytes=data.get("flow_bytes"),
            model_name=data.get("model_name") or "IsolationForest-v1.2",
            status=raw_status,
            is_resolved=is_resolved,
            resolved_at=utc_now() if is_resolved else None,
        )
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def resolve(
        self, db: Session, alert_id: int, resolved_by: str = "Administrator"
    ) -> Optional[SecurityAlert]:
        alert = self.get_by_id(db, alert_id)
        if alert:
            alert.is_resolved = True
            alert.status = "RESOLVED"
            alert.resolved_at = utc_now()
            alert.resolved_by = resolved_by
            db.commit()
            db.refresh(alert)
        return alert

    def update_status(
        self,
        db: Session,
        *,
        alert_id: int,
        new_status: str,
        resolved_by: Optional[str] = "Administrator",
    ) -> Optional[SecurityAlert]:
        alert = self.get_by_id(db, alert_id)
        if not alert:
            return None

        normalized = new_status.strip().upper()
        if normalized == "OPEN":
            normalized = "NEW"

        alert.status = normalized
        if normalized in ("RESOLVED", "FALSE_POSITIVE", "IGNORED"):
            alert.is_resolved = True
            alert.resolved_at = utc_now()
            alert.resolved_by = resolved_by
        else:
            alert.is_resolved = False
            alert.resolved_at = None
            alert.resolved_by = None

        db.add(alert)
        db.commit()
        db.refresh(alert)
        return alert

    def get_multi(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 50,
        severity: Optional[str] = None,
        is_resolved: Optional[bool] = None,
        status: Optional[str] = None,
        alert_type: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> List[SecurityAlert]:
        items, _ = self.get_multi_paginated(
            db,
            skip=skip,
            limit=limit,
            severity=severity,
            is_resolved=is_resolved,
            status=status,
            alert_type=alert_type,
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
        severity: Optional[str] = None,
        is_resolved: Optional[bool] = None,
        status: Optional[str] = None,
        alert_type: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> Tuple[List[SecurityAlert], int]:
        stmt = select(SecurityAlert)
        count_stmt = select(func.count(SecurityAlert.id))

        filters = []
        if severity and severity.lower() != "all":
            sev = severity.upper()
            if sev == "WARNING":
                filters.append(SecurityAlert.severity.in_(["HIGH", "MEDIUM", "WARNING"]))
            elif sev == "INFO":
                filters.append(SecurityAlert.severity.in_(["LOW", "INFO"]))
            else:
                filters.append(SecurityAlert.severity == sev)

        if is_resolved is not None:
            filters.append(SecurityAlert.is_resolved.is_(is_resolved))

        if status and status.lower() != "all":
            st = status.upper()
            if st == "OPEN":
                filters.append(SecurityAlert.status.in_(["NEW", "OPEN"]))
            else:
                filters.append(SecurityAlert.status == st)

        if alert_type:
            filters.append(SecurityAlert.alert_type == alert_type.upper())
        if start_time:
            filters.append(SecurityAlert.created_at >= start_time)
        if end_time:
            filters.append(SecurityAlert.created_at <= end_time)

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        total = db.scalar(count_stmt) or 0
        items = list(
            db.scalars(
                stmt.order_by(desc(SecurityAlert.created_at)).offset(skip).limit(limit)
            ).all()
        )
        return items, total

    def get_severity_counts(
        self, db: Session, unresolved_only: bool = True
    ) -> List[dict]:
        stmt = select(
            SecurityAlert.severity, func.count(SecurityAlert.id).label("count")
        )
        if unresolved_only:
            stmt = stmt.where(SecurityAlert.is_resolved.is_(False))
        stmt = stmt.group_by(SecurityAlert.severity)

        results = db.execute(stmt).all()
        counts_map = {r.severity: r.count for r in results}
        tiers = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]
        return [{"severity": tier, "count": counts_map.get(tier, 0)} for tier in tiers]

    def get_stats(self, db: Session) -> AlertStats:
        total = db.scalar(select(func.count(SecurityAlert.id))) or 0

        def _count_sev(sev: str) -> int:
            return (
                db.scalar(
                    select(func.count(SecurityAlert.id)).where(
                        SecurityAlert.severity == sev
                    )
                )
                or 0
            )

        def _count_status(st_list: List[str]) -> int:
            return (
                db.scalar(
                    select(func.count(SecurityAlert.id)).where(
                        SecurityAlert.status.in_(st_list)
                    )
                )
                or 0
            )

        return AlertStats(
            total_alerts=total,
            critical_count=_count_sev("CRITICAL"),
            high_count=_count_sev("HIGH"),
            medium_count=_count_sev("MEDIUM"),
            low_count=_count_sev("LOW"),
            new_count=_count_status(["NEW", "OPEN"]),
            acknowledged_count=_count_status(["ACKNOWLEDGED"]),
            resolved_count=_count_status(["RESOLVED", "FALSE_POSITIVE"]),
        )

    def count_active(self, db: Session) -> int:
        return (
            db.scalar(
                select(func.count(SecurityAlert.id)).where(
                    SecurityAlert.is_resolved.is_(False)
                )
            )
            or 0
        )

    def get_recent(self, db: Session, *, limit: int = 5) -> List[SecurityAlert]:
        return list(
            db.scalars(
                select(SecurityAlert)
                .order_by(desc(SecurityAlert.created_at))
                .limit(limit)
            ).all()
        )


crud_alert = CRUDAlert()
