import os
import requests

# Backend API Configuration
BACKEND_API_URL = os.getenv("NETGUARD_BACKEND_URL", "http://127.0.0.1:8000/api/v1")

# Shared HTTP session ignoring system proxy variables for local/LAN backend communication
http_session = requests.Session()
http_session.trust_env = False

# Packet Capture & Flushing intervals
BATCH_FLUSH_INTERVAL = float(os.getenv("NETGUARD_BATCH_INTERVAL", "2.0"))  # Seconds
MAX_BATCH_SIZE = int(os.getenv("NETGUARD_MAX_BATCH_SIZE", "150"))

# QoS Probing configuration
QOS_PROBE_INTERVAL = float(os.getenv("NETGUARD_QOS_INTERVAL", "3.0"))  # Seconds
QOS_PROBE_HOST = os.getenv("NETGUARD_PING_TARGET", "8.8.8.8")  # Gateway or DNS
INTERFACE_NAME = os.getenv("NETGUARD_INTERFACE", "eth0")

# ML Anomaly Detection (Isolation Forest)
ANOMALY_CHECK_INTERVAL = float(os.getenv("NETGUARD_ML_INTERVAL", "5.0"))  # Seconds
ANOMALY_SCORE_THRESHOLD = float(os.getenv("NETGUARD_ANOMALY_THRESHOLD", "-0.45"))
