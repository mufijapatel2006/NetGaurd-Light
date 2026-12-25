from fastapi import APIRouter
from app.api.v1.endpoints import traffic, qos, anomalies, alerts, dashboard

api_router = APIRouter()

api_router.include_router(dashboard.router, prefix="/dashboard", tags=["Dashboard"])
api_router.include_router(traffic.router, prefix="/traffic", tags=["Traffic Monitoring"])
api_router.include_router(qos.router, prefix="/qos", tags=["QoS & Performance"])
api_router.include_router(anomalies.router, prefix="/anomalies", tags=["ML Anomalies"])
api_router.include_router(alerts.router, prefix="/alerts", tags=["Security Alerts"])
