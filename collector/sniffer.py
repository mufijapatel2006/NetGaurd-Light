import threading
import time
from typing import List, Dict, Any, Optional
from datetime import datetime
import requests
import psutil

from collector.config import BACKEND_API_URL, BATCH_FLUSH_INTERVAL, MAX_BATCH_SIZE, http_session

# Try importing Scapy
SCAPY_AVAILABLE = False
try:
    from scapy.all import sniff, IP, TCP, UDP, ICMP
    SCAPY_AVAILABLE = True
except Exception:
    pass


class LiveTrafficSniffer:
    """Sniffs live network packets and flushes them in batches to NetGuard-Lite backend."""

    def __init__(self):
        self.buffer: List[Dict[str, Any]] = []
        self.lock = threading.Lock()
        self.is_running = False
        self.worker_thread: Optional[threading.Thread] = None
        self.flush_thread: Optional[threading.Thread] = None

    def _parse_scapy_packet(self, packet):
        """Extracts required network features from a captured Scapy packet."""
        if not packet.haslayer(IP):
            return

        ip_layer = packet.getlayer(IP)
        src_ip = ip_layer.src
        dst_ip = ip_layer.dst
        pkt_len = len(packet)
        proto_str = "OTHER"
        src_port = None
        dst_port = None
        tcp_flags_str = None

        if packet.haslayer(TCP):
            proto_str = "TCP"
            tcp_layer = packet.getlayer(TCP)
            src_port = tcp_layer.sport
            dst_port = tcp_layer.dport
            # Extract flags: S=SYN, A=ACK, F=FIN, R=RST, P=PSH
            flags = []
            flag_val = int(tcp_layer.flags)
            if flag_val & 0x02: flags.append("SYN")
            if flag_val & 0x10: flags.append("ACK")
            if flag_val & 0x01: flags.append("FIN")
            if flag_val & 0x04: flags.append("RST")
            if flag_val & 0x08: flags.append("PSH")
            tcp_flags_str = ", ".join(flags) if flags else None

        elif packet.haslayer(UDP):
            proto_str = "UDP"
            udp_layer = packet.getlayer(UDP)
            src_port = udp_layer.sport
            dst_port = udp_layer.dport

        elif packet.haslayer(ICMP):
            proto_str = "ICMP"

        record = {
            "timestamp": datetime.utcnow().isoformat(),
            "src_ip": src_ip,
            "dst_ip": dst_ip,
            "src_port": src_port,
            "dst_port": dst_port,
            "protocol": proto_str,
            "packet_length": pkt_len,
            "tcp_flags": tcp_flags_str,
            "flow_duration_ms": 1.0,
        }

        with self.lock:
            self.buffer.append(record)

    def _scapy_sniff_loop(self):
        """Runs the Scapy packet capture loop."""
        print(">> [Sniffer] Starting live packet capture via Scapy...")
        try:
            sniff(
                prn=self._parse_scapy_packet,
                store=False,
                stop_filter=lambda _: not self.is_running,
            )
        except Exception as e:
            print(f"[!] Scapy capture error (Npcap missing or admin privileges needed): {e}")
            print(">> [Sniffer] Switching to Socket/Connection Sniffer Fallback mode...")
            self._socket_fallback_loop()

    def _socket_fallback_loop(self):
        """Fallback sniffer monitoring active system socket connections via psutil."""
        print(">> [Sniffer] Running active socket connection sampler fallback...")
        while self.is_running:
            try:
                conns = psutil.net_connections(kind="inet")
                now_iso = datetime.utcnow().isoformat()
                with self.lock:
                    for conn in conns:
                        if conn.raddr and conn.laddr:
                            proto = "TCP" if conn.type == 1 else "UDP"
                            self.buffer.append({
                                "timestamp": now_iso,
                                "src_ip": conn.laddr.ip,
                                "dst_ip": conn.raddr.ip,
                                "src_port": conn.laddr.port,
                                "dst_port": conn.raddr.port,
                                "protocol": proto,
                                "packet_length": 64,
                                "tcp_flags": "ESTABLISHED" if conn.status == "ESTABLISHED" else conn.status,
                                "flow_duration_ms": 10.0,
                            })
            except Exception:
                pass
            time.sleep(2.0)

    def _flush_loop(self):
        """Periodically flushes buffered records to the backend in bulk."""
        while self.is_running:
            time.sleep(BATCH_FLUSH_INTERVAL)
            self.flush()

    def flush(self):
        records_to_send = []
        with self.lock:
            if not self.buffer:
                return
            records_to_send = self.buffer[:MAX_BATCH_SIZE]
            self.buffer = self.buffer[MAX_BATCH_SIZE:]

        if records_to_send:
            try:
                url = f"{BACKEND_API_URL}/traffic/ingest/bulk"
                res = http_session.post(url, json={"records": records_to_send}, timeout=5)
                if res.status_code == 201:
                    print(f"   [+] Ingested {len(records_to_send)} live traffic records -> Backend")
                else:
                    print(f"[!] Bulk ingest failed (Status {res.status_code}): {res.text}")
            except Exception as e:
                print(f"[!] Backend connection failed while sending traffic: {e}")

    def start(self):
        self.is_running = True
        if SCAPY_AVAILABLE:
            self.worker_thread = threading.Thread(target=self._scapy_sniff_loop, daemon=True)
        else:
            self.worker_thread = threading.Thread(target=self._socket_fallback_loop, daemon=True)

        self.worker_thread.start()

        self.flush_thread = threading.Thread(target=self._flush_loop, daemon=True)
        self.flush_thread.start()

    def stop(self):
        self.is_running = False
        self.flush()
