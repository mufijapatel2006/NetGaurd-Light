from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.crud.crud_alert import crud_alert
from app.schemas.alert import (
    AlertCreate,
    AlertUpdate,
    AlertResponse,
    AlertStats,
    PaginatedAlertResponse,
)

router = APIRouter()


@router.post(
    "",
    response_model=AlertResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new security or QoS alert",
)
def create_alert(
    *,
    db: Session = Depends(get_db),
    alert_in: AlertCreate,
):
    return crud_alert.create(db, obj_in=alert_in)


@router.get(
    "",
    response_model=PaginatedAlertResponse,
    summary="List security alerts with filtering",
)
def get_alerts(
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=500),
    severity: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    alert_type: Optional[str] = Query(None),
    start_time: Optional[datetime] = Query(None),
    end_time: Optional[datetime] = Query(None),
):
    skip = (page - 1) * limit
    items, total = crud_alert.get_multi_paginated(
        db,
        skip=skip,
        limit=limit,
        severity=severity,
        status=status_filter,
        alert_type=alert_type,
        start_time=start_time,
        end_time=end_time,
    )
    return PaginatedAlertResponse(
        total=total,
        page=page,
        limit=limit,
        items=items,
    )


@router.get(
    "/stats",
    response_model=AlertStats,
    summary="Get security alert statistics",
)
def get_alert_statistics(db: Session = Depends(get_db)):
    return crud_alert.get_stats(db)


@router.get(
    "/{alert_id}",
    response_model=AlertResponse,
    summary="Get a specific alert by ID",
)
def get_alert_by_id(
    alert_id: int,
    db: Session = Depends(get_db),
):
    alert = crud_alert.get_by_id(db, alert_id=alert_id)
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alert with ID {alert_id} not found",
        )
    return alert


@router.patch(
    "/{alert_id}",
    response_model=AlertResponse,
    summary="Update alert status (acknowledge or resolve)",
)
def update_alert_status(
    alert_id: int,
    update_in: AlertUpdate,
    db: Session = Depends(get_db),
):
    updated = crud_alert.update_status(
        db,
        alert_id=alert_id,
        new_status=update_in.status,
        resolved_by=update_in.resolved_by or "Administrator",
    )
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alert with ID {alert_id} not found",
        )
    return updated
