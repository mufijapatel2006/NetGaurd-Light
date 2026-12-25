import asyncio
import html
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, HTMLResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import engine, SessionLocal, get_db, ACTIVE_DATABASE_URL
from app.db.base import Base
import app.models  # noqa: F401
from app.api.v1.api import api_router
from app.api.frontend_routes import (
    router as frontend_router,
    build_edge_health_payload,
    health_check,
    get_dashboard_overview,
    list_traffic,
    get_protocol_distribution,
    get_top_talkers,
    get_latest_qos,
    list_alerts,
)
from app.crud import crud_stats, crud_qos, crud_traffic, crud_alert, crud_node


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize all database tables on startup if not present."""
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    description=(
        "NetGuard-Lite Central Backend API: Edge-based Network Security "
        "and QoS Monitoring System using Machine Learning (Isolation Forest)."
    ),
    version="1.0.0",
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Configure CORS for React dashboard communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={
            "error": "InternalServerError",
            "message": str(exc),
            "path": request.url.path,
        },
    )


# Mount unified API routers
app.include_router(frontend_router, prefix="/api")
app.include_router(api_router, prefix=settings.API_V1_STR)


@app.websocket("/ws/live")
async def websocket_live_telemetry(websocket: WebSocket):
    """Push live overview, latest QoS tick, and edge health every 3 seconds."""
    await websocket.accept()
    try:
        while True:
            db = SessionLocal()
            try:
                overview = crud_stats.get_frontend_overview(db)
                latest_qos = crud_qos.get_latest(db)
                edge_health = build_edge_health_payload(db)
                point = None
                if latest_qos:
                    point = {
                        "timestamp": latest_qos.timestamp.strftime("%H:%M:%S"),
                        "throughput_mbps": round(latest_qos.throughput_mbps, 2),
                        "latency_ms": round(latest_qos.latency_ms, 2),
                        "packet_loss_pct": round(latest_qos.packet_loss_pct, 2),
                        "jitter_ms": round(latest_qos.jitter_ms, 2),
                    }
            finally:
                db.close()

            await websocket.send_json(
                {
                    "type": "telemetry_tick",
                    "overview": overview,
                    "point": point,
                    "edge_health": edge_health,
                }
            )
            await asyncio.sleep(3.0)
    except WebSocketDisconnect:
        pass


@app.get("/", tags=["System"])
def root(request: Request, db: Session = Depends(get_db)):
    """Root health, database diagnostics, and live data preview."""
    accept = request.headers.get("accept", "")
    if "text/html" not in accept:
        return {
            "system": "NetGuard-Lite",
            "description": "Low-Cost Edge-Based Network Security & QoS Monitoring Backend",
            "version": "1.0.0",
            "status": "online",
            "docs_url": "/docs",
            "api_url": "/api",
            "api_v1": settings.API_V1_STR,
        }

    stats = crud_stats.get_dashboard_overview(db)
    flows = crud_traffic.get_multi(db, limit=10)
    alerts = crud_alert.get_recent(db, limit=5)
    nodes = crud_node.get_multi(db, limit=10)
    db_engine = ACTIVE_DATABASE_URL.split("://")[0]

    flow_rows = "".join(
        f"<tr><td>{html.escape(str(f.src_ip))}:{f.src_port or '-'}</td>"
        f"<td>{html.escape(str(f.dst_ip))}:{f.dst_port or '-'}</td>"
        f"<td>{html.escape(str(f.protocol))}</td>"
        f"<td>{f.packet_count} pkts / {f.byte_count} B</td>"
        f"<td>{html.escape(str(f.tcp_flags or '-'))}</td></tr>"
        for f in flows
    ) or "<tr><td colspan='5'>No traffic rows yet</td></tr>"

    alert_rows = "".join(
        f"<tr><td>{a.id}</td><td>{html.escape(str(a.severity))}</td>"
        f"<td>{html.escape(str(a.title))}</td><td>{html.escape(str(a.status))}</td></tr>"
        for a in alerts
    ) or "<tr><td colspan='4'>No alerts yet</td></tr>"

    html_body = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta http-equiv="refresh" content="5" />
  <title>NetGuard-Lite Backend &amp; Database</title>
  <style>
    body {{ font-family: system-ui, sans-serif; background: #0B0D11; color: #E2E8F0; margin: 0; padding: 24px; }}
    .wrap {{ max-width: 1100px; margin: 0 auto; }}
    .card {{ background: #12151C; border: 1px solid #232936; border-radius: 8px; padding: 16px; margin-bottom: 16px; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; margin-bottom: 16px; }}
    .kpi {{ background: #0B0D11; border: 1px solid #232936; border-radius: 6px; padding: 12px; }}
    .kpi .lbl {{ font-size: 11px; text-transform: uppercase; color: #94A3B8; }}
    .kpi .val {{ font-size: 22px; font-weight: 700; margin-top: 4px; color: #38BDF8; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
    th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid #232936; }}
    th {{ color: #94A3B8; font-size: 11px; text-transform: uppercase; }}
    a {{ color: #60A5FA; text-decoration: none; margin-right: 14px; font-size: 13px; }}
    a:hover {{ text-decoration: underline; }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="card">
      <h1 style="margin:0 0 6px 0;font-size:20px;">NetGuard-Lite FastAPI &amp; Database Status</h1>
      <div style="font-size:13px;color:#94A3B8;margin-bottom:12px;">
        Engine: <strong style="color:#34D399;">{html.escape(db_engine.upper())}</strong> &bull;
        Auto-refreshes every 5s &bull;
        <a href="http://127.0.0.1:5173/">Open React Dashboard</a>
        <a href="/docs">Swagger API Docs (/docs)</a>
        <a href="/api/overview">JSON Overview</a>
        <a href="/api/traffic">JSON Traffic</a>
        <a href="/api/alerts">JSON Alerts</a>
        <a href="/api/nodes">JSON Nodes</a>
      </div>
      <div class="grid">
        <div class="kpi"><div class="lbl">Network Flows</div><div class="val">{stats['total_flows']}</div></div>
        <div class="kpi"><div class="lbl">Registered Nodes</div><div class="val">{len(nodes)}</div></div>
        <div class="kpi"><div class="lbl">Anomalies</div><div class="val">{stats['total_anomalies_detected']}</div></div>
        <div class="kpi"><div class="lbl">Open Alerts</div><div class="val">{stats['unresolved_alerts_count']}</div></div>
        <div class="kpi"><div class="lbl">Avg Latency</div><div class="val">{stats['average_latency_ms']} ms</div></div>
      </div>
    </div>
    <div class="card">
      <h2 style="margin:0 0 10px 0;font-size:15px;">Latest Database Traffic Records (network_traffic)</h2>
      <table><thead><tr><th>Source</th><th>Destination</th><th>Protocol</th><th>Volume</th><th>Flags</th></tr></thead><tbody>{flow_rows}</tbody></table>
    </div>
    <div class="card">
      <h2 style="margin:0 0 10px 0;font-size:15px;">Latest Security Alerts (security_alerts)</h2>
      <table><thead><tr><th>ID</th><th>Severity</th><th>Title</th><th>Status</th></tr></thead><tbody>{alert_rows}</tbody></table>
    </div>
  </div>
</body>
</html>"""
    return HTMLResponse(content=html_body)


__all__ = [
    "app",
    "health_check",
    "get_dashboard_overview",
    "list_traffic",
    "get_protocol_distribution",
    "get_top_talkers",
    "get_latest_qos",
    "list_alerts",
]
