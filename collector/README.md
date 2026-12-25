# NetGuard-Lite Edge Collector & ML Anomaly Module

This module runs on an edge monitoring device, computer lab workstation, or SPAN mirror port machine. It continuously captures network traffic, measures QoS performance metrics, runs Isolation Forest anomaly detection, and streams the results into the NetGuard-Lite central FastAPI backend.

---

## Architecture

1. **Traffic Sniffer (`sniffer.py`)**:
   - Captures live packets using **Scapy** (supports Ethernet & Wi-Fi).
   - If Npcap is not yet installed on Windows, it automatically activates a seamless **Socket/Connection Fallback** to sample active connections.
   - Flushes packets in batches to `POST /api/v1/traffic/ingest/bulk` every 2 seconds.
2. **QoS Telemetry (`qos_probe.py`)**:
   - Continuously computes real-time interface throughput (Mbps) and bandwidth utilization using `psutil`.
   - Sends lightweight ICMP pings to evaluate latency (ms), packet loss (%), and jitter (ms).
   - Transmits QoS samples to `POST /api/v1/qos/metrics`.
3. **Machine Learning Anomaly Engine (`anomaly_detector.py`)**:
   - Extracts network flow features over sliding time windows (packet rate, byte rate, SYN flag ratio, unique destination ports).
   - Evaluates features against an **Isolation Forest** model to detect anomalies such as port scans, broadcast storms, or traffic spikes.
   - Pushes detected anomalies (`POST /api/v1/anomalies`) and triggers alerts (`POST /api/v1/alerts`).

---

## Setup & Running

### 1. Prerequisites (For Raw Packet Sniffing on Windows)
- Install **[Npcap](https://npcap.com/#download)** with the option *"Install Npcap in WinPcap API-compatible Mode"*.
- For best results, open your PowerShell or Terminal as **Administrator**.

### 2. Configuration (Optional)
You can configure the backend target URL and probe parameters via environment variables:
```powershell
# Point to remote backend server in your lab network (defaults to http://127.0.0.1:8000/api/v1)
$env:NETGUARD_BACKEND_URL = "http://192.168.1.100:8000/api/v1"

# Target IP for latency & packet loss ping probes (e.g. your lab router/gateway)
$env:NETGUARD_PING_TARGET = "192.168.1.1"
```

### 3. Run the Collector
```powershell
# Activate your virtual environment
d:\net-gaurd\venv\Scripts\Activate.ps1

# Start the collector
python collector/main.py
```

Press `Ctrl + C` anytime to gracefully stop the collector.
