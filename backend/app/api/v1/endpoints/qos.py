from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.crud.crud_qos import crud_qos
from app.schemas.qos_metrics import (
    QoSMetricCreate,
    QoSMetricResponse,
    QoSHistoryResponse,
    QoSSummary,
)

router = APIRouter()


@router.post(
    "/metrics",
    response_model=QoSMetricResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ingest network performance / QoS metrics",
)
def record_qos_metric(
    *,
    db: Session = Depends(get_db),
    metric_in: QoSMetricCreate,
):
    return crud_qos.create(db, obj_in=metric_in)


@router.get(
    "/current",
    response_model=QoSSummary,
    summary="Get current real-time QoS snapshot & health status",
)
def get_current_qos(
    db: Session = Depends(get_db),
    interface: Optional[str] = Query("eth0"),
):
    return crud_qos.get_summary(db, interface=interface)


@router.get(
    "/history",
    response_model=QoSHistoryResponse,
    summary="Get QoS time-series data for charting",
)
def get_qos_history(
    db: Session = Depends(get_db),
    interface: Optional[str] = Query("eth0"),
    limit: int = Query(60, ge=10, le=1000),
):
    return crud_qos.get_history_response(db, interface=interface, limit=limit)
