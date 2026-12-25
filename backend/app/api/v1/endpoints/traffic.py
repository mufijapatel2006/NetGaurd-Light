from datetime import datetime
from typing import Optional, List
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.crud.crud_traffic import crud_traffic
from app.schemas.traffic import (
    TrafficCreate,
    TrafficBulkCreate,
    TrafficResponse,
    ProtocolDistribution,
    PaginatedTrafficResponse,
)

router = APIRouter()


@router.post(
    "/ingest",
    response_model=TrafficResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ingest a single network traffic/flow record",
)
def ingest_traffic(
    *,
    db: Session = Depends(get_db),
    traffic_in: TrafficCreate,
):
    return crud_traffic.create(db, obj_in=traffic_in)


@router.post(
    "/ingest/bulk",
    status_code=status.HTTP_201_CREATED,
    summary="Bulk ingest network traffic/flow records",
)
def ingest_traffic_bulk(
    *,
    db: Session = Depends(get_db),
    bulk_in: TrafficBulkCreate,
):
    records = crud_traffic.create_bulk(db, records=bulk_in.records)
    return {"status": "success", "ingested_count": len(records)}


@router.get(
    "",
    response_model=PaginatedTrafficResponse,
    summary="Query paginated traffic logs with filtering",
)
def get_traffic_logs(
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=500),
    protocol: Optional[str] = Query(None),
    ip: Optional[str] = Query(None),
    start_time: Optional[datetime] = Query(None),
    end_time: Optional[datetime] = Query(None),
):
    skip = (page - 1) * limit
    items, total = crud_traffic.get_multi_paginated(
        db,
        skip=skip,
        limit=limit,
        protocol=protocol,
        ip=ip,
        start_time=start_time,
        end_time=end_time,
    )
    return PaginatedTrafficResponse(
        total=total,
        page=page,
        limit=limit,
        items=items,
    )


@router.get(
    "/protocol-distribution",
    response_model=List[ProtocolDistribution],
    summary="Get network protocol breakdown",
)
def get_protocol_distribution(db: Session = Depends(get_db)):
    return crud_traffic.get_protocol_distribution(db)
