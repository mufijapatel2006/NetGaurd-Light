import sys
import os
import time
import signal

# Ensure project root is in sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from collector.config import (
    BACKEND_API_URL,
    QOS_PROBE_INTERVAL,
    ANOMALY_CHECK_INTERVAL,
)
from collector.sniffer import LiveTrafficSniffer
from collector.qos_probe import QoSProbe
from collector.anomaly_detector import EdgeAnomalyDetector


def main():
    print("=" * 65)
    print("  NetGuard-Lite Edge Network Collector & ML Anomaly Engine")
    print("=" * 65)
    print(f">> Target Backend API: {BACKEND_API_URL}")
    print(">> Initializing modules...")

    sniffer = LiveTrafficSniffer()
    qos_probe = QoSProbe()
    anomaly_detector = EdgeAnomalyDetector()

    # Graceful shutdown handler
    running = True

    def signal_handler(sig, frame):
        nonlocal running
        print("\n>> Stopping Edge Collector cleanly...")
        running = False
        sniffer.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)

    # Start live traffic sniffer
    sniffer.start()
    print(">> Sniffer running. Collecting live network packets...")

    last_qos_time = 0.0
    last_ml_time = time.time()

    try:
        while running:
            now = time.time()

            # 1. Periodic QoS Performance Sampling
            if now - last_qos_time >= QOS_PROBE_INTERVAL:
                qos_data = qos_probe.collect_and_send()
                if qos_data:
                    print(
                        f"[QoS] Throughput: {qos_data['throughput_mbps']} Mbps | "
                        f"Latency: {qos_data['latency_ms']} ms | "
                        f"Loss: {qos_data['packet_loss_pct']}% | "
                        f"Jitter: {qos_data['jitter_ms']} ms"
                    )
                last_qos_time = now

            # 2. Periodic ML Anomaly Evaluation (Isolation Forest)
            if now - last_ml_time >= ANOMALY_CHECK_INTERVAL:
                window_duration = now - last_ml_time
                # Copy current buffer snapshot for ML evaluation
                with sniffer.lock:
                    records_snapshot = list(sniffer.buffer)

                if records_snapshot:
                    anomaly_detector.analyze_and_report(records_snapshot, window_duration)

                last_ml_time = now

            time.sleep(0.5)

    except KeyboardInterrupt:
        print("\n>> Interrupted by user. Shutting down...")
    finally:
        sniffer.stop()


if __name__ == "__main__":
    main()
