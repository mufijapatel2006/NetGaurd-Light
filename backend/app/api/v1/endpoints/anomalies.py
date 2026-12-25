from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.crud.crud_anomaly import crud_anomaly
from app.schemas.anomaly import (
    AnomalyCreate,
    AnomalyResponse,
    PaginatedAnomalyResponse,
)

router = APIRouter()


@router.post(
    "",
    response_model=AnomalyResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ingest ML anomaly detection results",
)
def record_anomaly(
    *,
    db: Session = Depends(get_db),
    anomaly_in: AnomalyCreate,
):
    return crud_anomaly.create(db, obj_in=anomaly_in)


@router.get(
    "",
    response_model=PaginatedAnomalyResponse,
    summary="Get paginated detected anomalies",
)
def get_anomalies(
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=500),
    is_anomaly: Optional[bool] = Query(None),
    algorithm: Optional[str] = Query(None),
    start_time: Optional[datetime] = Query(None),
    end_time: Optional[datetime] = Query(None),
):
    skip = (page - 1) * limit
    items, total = crud_anomaly.get_multi_paginated(
        db,
        skip=skip,
        limit=limit,
        is_anomaly=is_anomaly,
        algorithm=algorithm,
        start_time=start_time,
        end_time=end_time,
    )
    return PaginatedAnomalyResponse(
        total=total,
        page=page,
        limit=limit,
        items=items,
    )
