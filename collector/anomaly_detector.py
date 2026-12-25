import time
import numpy as np
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
import requests
from sklearn.ensemble import IsolationForest

from collector.config import BACKEND_API_URL, ANOMALY_SCORE_THRESHOLD, http_session


class EdgeAnomalyDetector:
    """Evaluates live traffic feature vectors using an Isolation Forest ML model."""

    def __init__(self, contamination: float = 0.05):
        self.model = IsolationForest(
            n_estimators=100,
            contamination=contamination,
            random_state=42,
        )
        self._initialize_baseline_model()

    def _initialize_baseline_model(self):
        """Pre-warms the Isolation Forest with a synthetic baseline representing typical lab network flows:
        Features: [packet_rate, byte_rate, syn_ratio, unique_dst_ports]"""
        np.random.seed(42)
        normal_samples = np.column_stack([
            np.random.uniform(low=1, high=80, size=300),        # packet_rate (pps)
            np.random.uniform(low=64, high=120000, size=300),   # byte_rate (Bps)
            np.random.uniform(low=0.0, high=0.25, size=300),    # syn_ratio
            np.random.randint(1, 10, size=300),                 # unique_dst_ports
        ])
        self.model.fit(normal_samples)
        print(">> [ML Engine] Pre-trained Isolation Forest on normal lab network baseline.")

    def extract_features(self, records: List[Dict[str, Any]], window_sec: float) -> Optional[Dict[str, Any]]:
        """Extracts numerical features from a window of live captured traffic records."""
        if not records:
            return None

        total_pkts = len(records)
        packet_rate = round(total_pkts / max(window_sec, 1.0), 2)
        total_bytes = sum(r.get("packet_length", 0) for r in records)
        byte_rate = round(total_bytes / max(window_sec, 1.0), 2)

        # Count SYN packets
        syn_count = sum(
            1 for r in records if r.get("tcp_flags") and "SYN" in r["tcp_flags"]
        )
        syn_ratio = round(syn_count / total_pkts, 4) if total_pkts > 0 else 0.0

        unique_dst_ports = len(set(r.get("dst_port") for r in records if r.get("dst_port") is not None))
        unique_src_ips = len(set(r.get("src_ip") for r in records if r.get("src_ip")))

        return {
            "packet_rate": packet_rate,
            "byte_rate": byte_rate,
            "syn_ratio": syn_ratio,
            "unique_dst_ports": unique_dst_ports,
            "unique_src_ips": unique_src_ips,
            "total_packets_window": total_pkts,
        }

    def evaluate(self, features: Dict[str, Any]) -> Tuple[bool, float]:
        """Runs inference with Isolation Forest. Returns (is_anomaly, anomaly_score)."""
        feature_vector = np.array([[
            features["packet_rate"],
            features["byte_rate"],
            features["syn_ratio"],
            features["unique_dst_ports"],
        ]])

        score = float(self.model.decision_function(feature_vector)[0])
        prediction = self.model.predict(feature_vector)[0]  # -1 is anomaly, 1 is normal
        is_anomaly = bool(
            (prediction == -1 and score < -0.05)
            or score < ANOMALY_SCORE_THRESHOLD
            or features["syn_ratio"] > 0.65
            or features["packet_rate"] > 150
        )

        return is_anomaly, round(score, 4)

    def analyze_and_report(self, records: List[Dict[str, Any]], window_sec: float):
        """Extracts features, runs inference, and transmits anomaly and alert records if detected."""
        features = self.extract_features(records, window_sec)
        if not features:
            return

        is_anomaly, score = self.evaluate(features)

        if is_anomaly:
            print(f"[!] [ALERT] ML Anomaly Detected! Score: {score} | SYN Ratio: {features['syn_ratio']} | Rate: {features['packet_rate']} pps")
            now_iso = datetime.utcnow().isoformat()

            # Determine anomaly description
            desc = "Unusual network pattern detected by Isolation Forest."
            alert_type = "ANOMALY_TRAFFIC"
            severity = "HIGH"

            if features["syn_ratio"] > 0.6 and features["unique_dst_ports"] > 5:
                desc = f"Port scanning activity detected: {features['unique_dst_ports']} ports targeted with {features['syn_ratio']*100:.1f}% SYN ratio."
                alert_type = "PORT_SCAN"
            elif features["packet_rate"] > 150:
                desc = f"High volume traffic spike: {features['packet_rate']} packets/sec."
                alert_type = "TRAFFIC_SPIKE"
                severity = "CRITICAL"

            # 1. Post Anomaly
            anomaly_payload = {
                "timestamp": now_iso,
                "algorithm": "Isolation Forest",
                "anomaly_score": score,
                "is_anomaly": True,
                "feature_snapshot": features,
                "description": desc,
            }
            try:
                res = http_session.post(f"{BACKEND_API_URL}/anomalies", json=anomaly_payload, timeout=5)
                anomaly_id = res.json().get("id") if res.status_code == 201 else None

                # 2. Post Security Alert
                alert_payload = {
                    "timestamp": now_iso,
                    "anomaly_id": anomaly_id,
                    "severity": severity,
                    "alert_type": alert_type,
                    "title": f"Live Network Anomaly ({alert_type})",
                    "description": desc,
                    "status": "NEW",
                }
                http_session.post(f"{BACKEND_API_URL}/alerts", json=alert_payload, timeout=5)
            except Exception as e:
                print(f"[!] Failed to push anomaly/alert to backend: {e}")
