import time
import subprocess
import re
import statistics
import psutil
import requests
from typing import Optional, Dict, Any, Tuple, List
from datetime import datetime

from collector.config import BACKEND_API_URL, QOS_PROBE_HOST, INTERFACE_NAME, http_session


class QoSProbe:
    """Measures real-time network QoS performance (throughput, latency, packet loss, jitter)."""

    def __init__(self, target_host: str = QOS_PROBE_HOST, interface: str = INTERFACE_NAME):
        self.target_host = target_host
        self.interface = interface
        self.last_bytes_sent = None
        self.last_bytes_recv = None
        self.last_time = None

    def measure_throughput_mbps(self) -> Tuple[float, float]:
        """Calculates current throughput (Mbps) and approximate bandwidth utilization."""
        now = time.time()
        counters = psutil.net_io_counters()

        if self.last_time is None:
            self.last_bytes_sent = counters.bytes_sent
            self.last_bytes_recv = counters.bytes_recv
            self.last_time = now
            return 0.0, 0.0

        time_delta = now - self.last_time
        if time_delta <= 0:
            return 0.0, 0.0

        bytes_sent_delta = counters.bytes_sent - self.last_bytes_sent
        bytes_recv_delta = counters.bytes_recv - self.last_bytes_recv

        self.last_bytes_sent = counters.bytes_sent
        self.last_bytes_recv = counters.bytes_recv
        self.last_time = now

        # Convert bytes to bits, then to Megabits per second
        total_bytes = bytes_sent_delta + bytes_recv_delta
        throughput_mbps = round((total_bytes * 8) / (time_delta * 1_000_000), 2)

        # Baseline assumption: 100 Mbps standard lab switch port
        est_link_speed_mbps = 100.0
        bandwidth_util_pct = round(min((throughput_mbps / est_link_speed_mbps) * 100, 100.0), 2)

        return throughput_mbps, bandwidth_util_pct

    def _ping_host(self, host: str, count: int) -> Tuple[List[float], int]:
        rtts = []
        try:
            cmd = ["ping", "-n", str(count), "-w", "1000", host]
            result = subprocess.run(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=10
            )
            output = result.stdout
            matches = re.findall(r"time[<=](\d+)ms", output)
            for m in matches:
                rtts.append(max(float(m), 0.5))
            return rtts, count - len(rtts)
        except Exception:
            return [], count

    def measure_latency_and_loss(self, count: int = 4) -> Tuple[float, float, float]:
        """Ping target host (falling back to local loopback if external ICMP is blocked)."""
        rtts, lost = self._ping_host(self.target_host, count)
        if not rtts and self.target_host != "127.0.0.1":
            rtts, lost = self._ping_host("127.0.0.1", count)

        packet_loss_pct = round((lost / count) * 100.0, 2)
        avg_latency_ms = round(statistics.mean(rtts), 2) if rtts else 0.0

        # Calculate jitter (mean absolute deviation of consecutive RTT values)
        if len(rtts) > 1:
            diffs = [abs(rtts[i] - rtts[i - 1]) for i in range(1, len(rtts))]
            jitter_ms = round(statistics.mean(diffs), 2)
        else:
            jitter_ms = 0.0

        return avg_latency_ms, packet_loss_pct, jitter_ms

    def collect_and_send(self) -> Optional[Dict[str, Any]]:
        """Samples QoS metrics and transmits them to the NetGuard-Lite backend."""
        throughput_mbps, bandwidth_util_pct = self.measure_throughput_mbps()
        latency_ms, packet_loss_pct, jitter_ms = self.measure_latency_and_loss()

        payload = {
            "timestamp": datetime.utcnow().isoformat(),
            "interface_name": self.interface,
            "throughput_mbps": throughput_mbps,
            "bandwidth_util_pct": bandwidth_util_pct,
            "latency_ms": latency_ms,
            "packet_loss_pct": packet_loss_pct,
            "jitter_ms": jitter_ms,
        }

        try:
            url = f"{BACKEND_API_URL}/qos/metrics"
            res = http_session.post(url, json=payload, timeout=5)
            if res.status_code == 201:
                return payload
            else:
                print(f"[!] QoS send warning (Status {res.status_code}): {res.text}")
        except Exception as e:
            print(f"[!] QoS send connection error: {e}")

        return None
