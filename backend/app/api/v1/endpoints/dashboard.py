from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.crud.crud_traffic import crud_traffic
from app.crud.crud_qos import crud_qos
from app.crud.crud_anomaly import crud_anomaly
from app.crud.crud_alert import crud_alert
from app.schemas.dashboard import DashboardSummary

router = APIRouter()


@router.get(
    "/summary",
    response_model=DashboardSummary,
    summary="Get centralized dashboard overview",
)
def get_dashboard_summary(db: Session = Depends(get_db)):
    active_alerts = crud_alert.count_active(db)
    alert_stats = crud_alert.get_stats(db)

    if alert_stats.critical_count > 0:
        net_status = "UNDER_ATTACK"
    elif alert_stats.high_count > 0 or active_alerts > 5:
        net_status = "ELEVATED_RISK"
    else:
        net_status = "NORMAL"

    total_packets = crud_traffic.count_total(db)
    qos_summary = crud_qos.get_summary(db)
    protocols = crud_traffic.get_protocol_distribution(db)
    recent_alerts = crud_alert.get_recent(db, limit=5)
    recent_anomalies = crud_anomaly.get_recent(db, limit=5)

    return DashboardSummary(
        network_status=net_status,
        active_alerts_count=active_alerts,
        unresolved_anomalies_count=crud_anomaly.count_total(db),
        total_packets_recorded=total_packets,
        current_qos=qos_summary,
        protocol_distribution=protocols,
        recent_alerts=recent_alerts,
        recent_anomalies=recent_anomalies,
    )
