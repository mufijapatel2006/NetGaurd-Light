import React, { useState, useEffect, useMemo, useRef, useCallback } from 'react';
import {
  Activity,
  ShieldAlert,
  Gauge,
  Cpu,
  Plug,
  LogOut,
  Search,
  Download,
  RefreshCw,
  XCircle,
  ChevronRight,
  ChevronDown,
  Lock,
  Server,
  Wifi,
  Clock,
  FileCode2,
  Check,
  X,
  Radio,
  Zap,
} from 'lucide-react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  LineChart,
  Line,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts';

import { LiveTraffic } from './pages/LiveTraffic';
import { AnomalyDetection } from './pages/AnomalyDetection';

// ============================================================================
// MOCK / FALLBACK DATA GENERATORS (Used in Local Preview Mode)
// ============================================================================
const generateInitialTimeSeries = () => {
  const now = Date.now();
  const points = [];
  for (let i = 19; i >= 0; i--) {
    const t = new Date(now - i * 3000);
    const label = t.toTimeString().slice(0, 8);
    points.push({
      timestamp: label,
      throughput_mbps: +(145 + Math.sin(i * 0.4) * 35 + Math.random() * 20).toFixed(1),
      latency_ms: +(11 + Math.cos(i * 0.3) * 3 + Math.random() * 2.5).toFixed(1),
      packet_loss_pct: +(0.08 + Math.random() * 0.22).toFixed(2),
      jitter_ms: +(1.6 + Math.random() * 1.4).toFixed(2),
    });
  }
  return points;
};

const INITIAL_OVERVIEW = {
  status: 'healthy',
  active_pcs: 24,
  total_pcs: 28,
  throughput_mbps: 178.4,
  bandwidth_cap_mbps: 1000,
  avg_latency_ms: 12.6,
  packet_loss_pct: 0.14,
  jitter_ms: 2.1,
  active_alerts: 3,
  critical_alerts: 1,
  span_interface: 'eth0 (SPAN Mirror)',
  last_updated: new Date().toISOString(),
  protocol_distribution: [],
};

const INITIAL_ALERTS = [
  {
    id: 'ALT-2026-0841',
    timestamp: '2026-12-13 19:42:11',
    src_ip: '192.168.10.14',
    dst_ip: '192.168.10.1',
    src_port: 51822,
    dst_port: 22,
    protocol: 'TCP',
    anomaly_type: 'Port Scan (SYN Sweep)',
    severity: 'critical',
    confidence_score: 0.96,
    flow_packets: 1420,
    flow_bytes: 85200,
    status: 'open',
    model: 'IsolationForest-v1.2',
  },
  {
    id: 'ALT-2026-0840',
    timestamp: '2026-12-13 19:38:45',
    src_ip: '192.168.10.22',
    dst_ip: '142.250.193.78',
    src_port: 44312,
    dst_port: 443,
    protocol: 'HTTPS',
    anomaly_type: 'Sustained Bandwidth Spike',
    severity: 'warning',
    confidence_score: 0.89,
    flow_packets: 9840,
    flow_bytes: 14280400,
    status: 'open',
    model: 'IsolationForest-v1.2',
  },
  {
    id: 'ALT-2026-0839',
    timestamp: '2026-12-13 19:29:03',
    src_ip: '192.168.10.09',
    dst_ip: '192.168.10.255',
    src_port: 137,
    dst_port: 137,
    protocol: 'UDP',
    anomaly_type: 'Abnormal Broadcast Rate',
    severity: 'warning',
    confidence_score: 0.82,
    flow_packets: 610,
    flow_bytes: 48800,
    status: 'acknowledged',
    model: 'IsolationForest-v1.2',
  },
  {
    id: 'ALT-2026-0838',
    timestamp: '2026-12-13 19:12:50',
    src_ip: '192.168.10.18',
    dst_ip: '8.8.8.8',
    src_port: 53911,
    dst_port: 53,
    protocol: 'DNS',
    anomaly_type: 'Elevated DNS Query Frequency',
    severity: 'info',
    confidence_score: 0.74,
    flow_packets: 320,
    flow_bytes: 24320,
    status: 'resolved',
    model: 'IsolationForest-v1.2',
  },
];

const INITIAL_EDGE_HEALTH = {
  device_model: 'Raspberry Pi 4 Model B (8 GB LPDDR4)',
  os: 'Raspberry Pi OS Lite 64-bit',
  hostname: 'netguard-edge-lab01',
  uptime: '14d 06h 22m',
  cpu_usage_pct: 31.4,
  cpu_cores: [34, 29, 36, 27],
  ram_used_gb: 2.38,
  ram_total_gb: 8.0,
  temp_celsius: 52.4,
  ml_inference_latency_ms: 14.2,
  capture_engine: 'Scapy / psutil SPAN Flow Collector',
  packets_per_sec: 3420,
  dropped_packets_pct: 0.02,
  evaluation: {
    precision: 0.942,
    recall: 0.918,
    f1_score: 0.930,
    false_positive_rate: 0.019,
  },
};

const DEFAULT_PROTOCOL_DIST = [
  { name: 'TCP', value: 54, color: '#3B82F6' },
  { name: 'UDP', value: 28, color: '#8B5CF6' },
  { name: 'ICMP', value: 18, color: '#F59E0B' },
];

const PROTOCOL_COLOR_MAP = {
  TCP: '#3B82F6',
  HTTPS: '#06B6D4',
  UDP: '#8B5CF6',
  DNS: '#10B981',
  ICMP: '#F59E0B',
  OTHER: '#64748B',
};

const QOS_CLASSES = [
  { queue: 'Interactive / SSH / DNS', share: 14, avg_latency_ms: 6.2, status: 'Optimal' },
  { queue: 'Academic Web / LMS', share: 48, avg_latency_ms: 12.1, status: 'Optimal' },
  { queue: 'Bulk Downloads / Updates', share: 31, avg_latency_ms: 28.4, status: 'Monitored' },
  { queue: 'Unclassified / P2P', share: 7, avg_latency_ms: 41.0, status: 'Flagged' },
];

const API_CONTRACTS = [
  {
    method: 'POST',
    path: '/api/auth/login',
    desc: 'Authenticate operator and receive JWT access token',
    sample: { access_token: 'eyJhbGciOiJIUzI1NiIs...', token_type: 'bearer', user: { username: 'admin', role: 'Lab Administrator' } },
  },
  {
    method: 'GET',
    path: '/api/overview',
    desc: 'Top-level lab network status, throughput, latency, packet loss, active PCs & protocols',
    sample: INITIAL_OVERVIEW,
  },
  {
    method: 'GET',
    path: '/api/traffic?limit=50',
    desc: 'Flow-level network traffic records from PostgreSQL / SQLite',
    sample: [{ id: 1, src_ip: '192.168.1.10', dst_ip: '142.250.190.46', protocol: 'TCP', packet_count: 14, byte_count: 12480 }],
  },
  {
    method: 'GET',
    path: '/api/alerts?severity=all&limit=50',
    desc: 'List of ML-detected anomalies stored in PostgreSQL / SQLite',
    sample: [INITIAL_ALERTS[0]],
  },
  {
    method: 'PATCH',
    path: '/api/alerts/{id}',
    desc: 'Update alert triage status (acknowledged | resolved | false_positive)',
    sample: { id: 1, status: 'acknowledged' },
  },
  {
    method: 'GET',
    path: '/api/metrics/timeseries?window=1h',
    desc: 'Historical time-series points for bandwidth, latency, packet loss, and jitter',
    sample: [{ timestamp: '19:42:00', throughput_mbps: 178.4, latency_ms: 12.6, packet_loss_pct: 0.14, jitter_ms: 2.1 }],
  },
  {
    method: 'GET',
    path: '/api/anomalies?limit=50',
    desc: 'Isolation Forest ML detections with feature snapshots',
    sample: [{ id: 1, algorithm: 'IsolationForest_v1.2', anomaly_score: -0.62, anomaly_category: 'PORT_SCAN', status: 'CONFIRMED' }],
  },
  {
    method: 'GET',
    path: '/api/edge/health',
    desc: 'Edge host CPU, RAM, capture rate, and ML benchmark telemetry',
    sample: INITIAL_EDGE_HEALTH,
  },
  {
    method: 'WS',
    path: '/ws/live',
    desc: 'WebSocket stream pushing live metric ticks and overview updates',
    sample: { type: 'telemetry_tick', overview: INITIAL_OVERVIEW, point: { timestamp: '19:42:03', throughput_mbps: 181.2, latency_ms: 12.1, packet_loss_pct: 0.11, jitter_ms: 1.9 } },
  },
];

// ============================================================================
// UTILITY COMPONENTS
// ============================================================================
const SeverityBadge = ({ severity }) => {
  const s = String(severity || 'info').toLowerCase();
  const normalized = s === 'high' || s === 'medium' ? 'warning' : s === 'low' ? 'info' : s;
  const styles = {
    critical: 'bg-red-500/10 text-red-400 border-red-500/30',
    warning: 'bg-amber-500/10 text-amber-400 border-amber-500/30',
    info: 'bg-sky-500/10 text-sky-400 border-sky-500/30',
  };
  return (
    <span className={`inline-flex items-center px-2 py-0.5 text-xs font-medium rounded border uppercase tracking-wider ${styles[normalized] || styles.info}`}>
      {severity}
    </span>
  );
};

const StatusBadge = ({ status }) => {
  const st = String(status || 'open').toLowerCase();
  const normalized = st === 'new' ? 'open' : st;
  const styles = {
    open: 'bg-red-500/10 text-red-300 border-red-500/25',
    acknowledged: 'bg-amber-500/10 text-amber-300 border-amber-500/25',
    resolved: 'bg-emerald-500/10 text-emerald-300 border-emerald-500/25',
    false_positive: 'bg-slate-500/15 text-slate-300 border-slate-500/30',
  };
  const labels = {
    open: 'Open',
    acknowledged: 'Acknowledged',
    resolved: 'Resolved',
    false_positive: 'False Positive',
  };
  return (
    <span className={`inline-flex items-center px-2 py-0.5 text-xs font-medium rounded border ${styles[normalized] || styles.open}`}>
      {labels[normalized] || status}
    </span>
  );
};

const MetricCard = ({ label, value, subtext, statusColor = 'text-slate-100', icon: Icon }) => (
  <div className="bg-[#12151C] border border-[#232936] rounded-md p-4 flex flex-col justify-between">
    <div className="flex items-center justify-between mb-2">
      <span className="text-xs font-medium uppercase tracking-wider text-slate-400">{label}</span>
      {Icon && <Icon className="w-4 h-4 text-slate-500" />}
    </div>
    <div className={`text-2xl font-semibold tabular-nums ${statusColor}`}>{value}</div>
    {subtext && <div className="text-xs text-slate-400 mt-1 tabular-nums">{subtext}</div>}
  </div>
);

// ============================================================================
// LOGIN SCREEN
// ============================================================================
function LoginScreen({ apiBaseUrl, setApiBaseUrl, onAuthenticated }) {
  const [username, setUsername] = useState('admin');
  const [password, setPassword] = useState('admin');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleLiveLogin = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const res = await fetch(`${apiBaseUrl.replace(/\/$/, '')}/api/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password }),
      });
      if (!res.ok) {
        throw new Error(`Authentication failed (HTTP ${res.status})`);
      }
      const data = await res.json();
      onAuthenticated({
        mode: 'live',
        token: data.access_token || '',
        user: data.user || { username, role: 'Operator' },
      });
    } catch (err) {
      setError(`${err.message}. Ensure FastAPI is running at ${apiBaseUrl} with CORS enabled, or use Local Preview.`);
    } finally {
      setLoading(false);
    }
  };

  const handleLocalPreview = () => {
    onAuthenticated({
      mode: 'preview',
      token: null,
      user: { username: 'admin', role: 'Lab Administrator (Preview)' },
    });
  };

  return (
    <div className="min-h-screen bg-[#0B0D11] flex items-center justify-center p-4">
      <div className="w-full max-w-md bg-[#12151C] border border-[#232936] rounded-lg p-6">
        <div className="flex items-center gap-3 pb-5 mb-5 border-b border-[#232936]">
          <div className="w-9 h-9 rounded bg-blue-600/15 border border-blue-500/30 flex items-center justify-center">
            <ShieldAlert className="w-5 h-5 text-blue-400" />
          </div>
          <div>
            <h1 className="text-base font-semibold text-slate-100 tracking-tight">NetGuard-Lite</h1>
            <p className="text-xs text-slate-400">Edge Network Security &amp; QoS Console</p>
          </div>
        </div>

        <form onSubmit={handleLiveLogin} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1.5">FastAPI Backend URL</label>
            <input
              type="text"
              value={apiBaseUrl}
              onChange={(e) => setApiBaseUrl(e.target.value)}
              className="w-full bg-[#0B0D11] border border-[#232936] rounded px-3 py-2 text-sm text-slate-200 font-mono focus:outline-none focus:border-blue-500"
              placeholder="http://127.0.0.1:8000"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1.5">Operator Username</label>
            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              required
              className="w-full bg-[#0B0D11] border border-[#232936] rounded px-3 py-2 text-sm text-slate-200 focus:outline-none focus:border-blue-500"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1.5">Password (default: admin)</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter operator password"
              className="w-full bg-[#0B0D11] border border-[#232936] rounded px-3 py-2 text-sm text-slate-200 focus:outline-none focus:border-blue-500"
            />
          </div>

          {error && (
            <div className="p-3 rounded bg-red-500/10 border border-red-500/30 text-xs text-red-300 leading-relaxed">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white text-sm font-medium py-2.5 rounded transition-colors flex items-center justify-center gap-2 cursor-pointer"
          >
            <Lock className="w-4 h-4" />
            {loading ? 'Authenticating...' : 'Sign In to Live FastAPI'}
          </button>
        </form>

        <div className="relative my-5">
          <div className="absolute inset-0 flex items-center">
            <div className="w-full border-t border-[#232936]" />
          </div>
          <div className="relative flex justify-center text-xs">
            <span className="bg-[#12151C] px-2 text-slate-500">or evaluate without backend</span>
          </div>
        </div>

        <button
          type="button"
          onClick={handleLocalPreview}
          className="w-full bg-[#171B24] hover:bg-[#1E2330] border border-[#232936] text-slate-200 text-sm font-medium py-2.5 rounded transition-colors cursor-pointer"
        >
          Open in Local Preview Mode
        </button>

        <p className="text-[11px] text-slate-500 text-center mt-4">
          Passive SPAN Port Monitor &bull; Integrated FastAPI + PostgreSQL/SQLite
        </p>
      </div>
    </div>
  );
}

// ============================================================================
// MAIN APPLICATION
// ============================================================================
export default function App() {
  const [apiBaseUrl, setApiBaseUrl] = useState('');
  const [session, setSession] = useState({
    mode: 'live',
    token: null,
    user: { username: 'admin', role: 'Lab Administrator' },
  });
  const [activeTab, setActiveTab] = useState('overview');

  // Core state
  const [overview, setOverview] = useState(INITIAL_OVERVIEW);
  const [timeSeries, setTimeSeries] = useState(generateInitialTimeSeries);
  const [alerts, setAlerts] = useState(INITIAL_ALERTS);
  const [edgeHealth, setEdgeHealth] = useState(INITIAL_EDGE_HEALTH);

  // Connection controls
  const [transport, setTransport] = useState('rest');
  const [pollIntervalMs, setPollIntervalMs] = useState(3000);
  const [connectionState, setConnectionState] = useState('preview');
  const [lastSync, setLastSync] = useState(new Date().toTimeString().slice(0, 8));

  // Alerts filters & drawer
  const [searchQuery, setSearchQuery] = useState('');
  const [severityFilter, setSeverityFilter] = useState('all');
  const [statusFilter, setStatusFilter] = useState('all');
  const [selectedAlert, setSelectedAlert] = useState(null);

  // API tester state
  const [endpointResults, setEndpointResults] = useState({});
  const [testingEndpoints, setTestingEndpoints] = useState(false);
  const [expandedContract, setExpandedContract] = useState(null);

  const wsRef = useRef(null);

  const authHeaders = useMemo(() => {
    const h = { 'Content-Type': 'application/json' };
    if (session?.token) h.Authorization = `Bearer ${session.token}`;
    return h;
  }, [session]);

  const fetchLiveData = useCallback(async () => {
    const base = apiBaseUrl.replace(/\/$/, '');
    try {
      const [ovRes, alRes, tsRes, edRes] = await Promise.all([
        fetch(`${base}/api/overview`, { headers: authHeaders }),
        fetch(`${base}/api/alerts?severity=all&limit=50`, { headers: authHeaders }),
        fetch(`${base}/api/metrics/timeseries?window=1h`, { headers: authHeaders }),
        fetch(`${base}/api/edge/health`, { headers: authHeaders }),
      ]);
      if (!ovRes.ok) throw new Error('Overview request failed');
      const [ovData, alData, tsData, edData] = await Promise.all([
        ovRes.json(),
        alRes.ok ? alRes.json() : Promise.resolve(null),
        tsRes.ok ? tsRes.json() : Promise.resolve(null),
        edRes.ok ? edRes.json() : Promise.resolve(null),
      ]);
      setOverview(ovData);
      if (Array.isArray(alData)) setAlerts(alData);
      if (Array.isArray(tsData) && tsData.length > 0) setTimeSeries(tsData);
      if (edData) setEdgeHealth(edData);
      setConnectionState('connected');
      setLastSync(new Date().toTimeString().slice(0, 8));
    } catch {
      setConnectionState('error');
    }
  }, [apiBaseUrl, authHeaders]);

  useEffect(() => {
    if (!session) return;

    if (session.mode === 'preview') {
      setConnectionState('preview');
      const id = setInterval(() => {
        const nowLabel = new Date().toTimeString().slice(0, 8);
        const nextTp = +(150 + Math.random() * 65).toFixed(1);
        const nextLat = +(10.5 + Math.random() * 5.2).toFixed(1);
        const nextLoss = +(0.05 + Math.random() * 0.25).toFixed(2);
        const nextJit = +(1.4 + Math.random() * 1.6).toFixed(2);

        setTimeSeries((prev) => [
          ...prev.slice(-19),
          { timestamp: nowLabel, throughput_mbps: nextTp, latency_ms: nextLat, packet_loss_pct: nextLoss, jitter_ms: nextJit },
        ]);
        setOverview((prev) => ({
          ...prev,
          throughput_mbps: nextTp,
          avg_latency_ms: nextLat,
          packet_loss_pct: nextLoss,
          jitter_ms: nextJit,
          last_updated: new Date().toISOString(),
        }));
        setEdgeHealth((prev) => ({
          ...prev,
          cpu_usage_pct: +(27 + Math.random() * 11).toFixed(1),
          ram_used_gb: +(2.3 + Math.random() * 0.25).toFixed(2),
          temp_celsius: +(51.5 + Math.random() * 2.1).toFixed(1),
          ml_inference_latency_ms: +(12.5 + Math.random() * 4.0).toFixed(1),
          packets_per_sec: Math.round(3100 + Math.random() * 650),
        }));
        setLastSync(nowLabel);
      }, pollIntervalMs);
      return () => clearInterval(id);
    }

    if (transport === 'ws') {
      fetchLiveData();
      const baseOrigin = apiBaseUrl.trim() ? apiBaseUrl.replace(/\/$/, '') : window.location.origin;
      const wsUrl = baseOrigin.replace(/^http/, 'ws') + '/ws/live';
      try {
        const ws = new WebSocket(wsUrl);
        wsRef.current = ws;
        ws.onopen = () => setConnectionState('connected');
        ws.onmessage = (evt) => {
          try {
            const msg = JSON.parse(evt.data);
            if (msg.overview) setOverview(msg.overview);
            if (msg.point) {
              setTimeSeries((prev) => {
                const last = prev[prev.length - 1];
                if (last && last.timestamp === msg.point.timestamp) return prev;
                return [...prev.slice(-29), msg.point];
              });
            }
            if (msg.alert) setAlerts((prev) => [msg.alert, ...prev]);
            if (msg.edge_health) setEdgeHealth(msg.edge_health);
            setLastSync(new Date().toTimeString().slice(0, 8));
          } catch {
            // ignore malformed frame
          }
        };
        ws.onerror = () => setConnectionState('error');
        ws.onclose = () => setConnectionState('error');
        return () => ws.close();
      } catch {
        setConnectionState('error');
      }
    } else {
      fetchLiveData();
      const id = setInterval(fetchLiveData, pollIntervalMs);
      return () => clearInterval(id);
    }
  }, [session, transport, pollIntervalMs, apiBaseUrl, fetchLiveData]);

  const updateAlertStatus = async (alertId, newStatus) => {
    setAlerts((prev) => prev.map((a) => (a.id === alertId ? { ...a, status: newStatus } : a)));
    if (selectedAlert?.id === alertId) {
      setSelectedAlert((prev) => (prev ? { ...prev, status: newStatus } : null));
    }
    if (session?.mode === 'live') {
      try {
        const res = await fetch(`${apiBaseUrl.replace(/\/$/, '')}/api/alerts/${alertId}`, {
          method: 'PATCH',
          headers: authHeaders,
          body: JSON.stringify({ status: newStatus }),
        });
        if (res.ok) {
          fetchLiveData();
        }
      } catch {
        // Optimistic update preserved; backend sync retry on next poll
      }
    }
  };

  const exportAlertsCsv = () => {
    const headers = ['ID', 'Timestamp', 'Source IP', 'Dest IP', 'Protocol', 'Anomaly Type', 'Severity', 'Confidence', 'Status'];
    const rows = filteredAlerts.map((a) => [
      a.display_id || a.id,
      a.timestamp,
      a.src_ip,
      a.dst_ip,
      a.protocol,
      `"${a.anomaly_type}"`,
      a.severity,
      a.confidence_score,
      a.status,
    ]);
    const csv = [headers.join(','), ...rows.map((r) => r.join(','))].join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `netguard-alerts-${new Date().toISOString().slice(0, 10)}.csv`;
    link.click();
    URL.revokeObjectURL(url);
  };

  const testAllEndpoints = async () => {
    setTestingEndpoints(true);
    const base = apiBaseUrl.replace(/\/$/, '');
    const targets = [
      '/api/health',
      '/api/overview',
      '/api/alerts?severity=all&limit=5',
      '/api/metrics/timeseries?window=1h',
      '/api/traffic?limit=5',
      '/api/anomalies?limit=5',
      '/api/nodes?limit=10',
      '/api/edge/health',
    ];
    const results = {};
    for (const path of targets) {
      const start = performance.now();
      try {
        const res = await fetch(`${base}${path}`, { headers: authHeaders });
        const ms = Math.round(performance.now() - start);
        results[path] = { ok: res.ok, status: res.status, latencyMs: ms };
      } catch {
        results[path] = { ok: false, status: 'UNREACHABLE', latencyMs: 0 };
      }
    }
    setEndpointResults(results);
    setTestingEndpoints(false);
  };

  const filteredAlerts = useMemo(() => {
    return alerts.filter((a) => {
      const sev = String(a.severity || '').toLowerCase();
      const st = String(a.status || '').toLowerCase();
      if (severityFilter !== 'all' && sev !== severityFilter) return false;
      if (statusFilter !== 'all' && st !== statusFilter) return false;
      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase();
        return (
          String(a.id).toLowerCase().includes(q) ||
          String(a.display_id || '').toLowerCase().includes(q) ||
          String(a.src_ip || '').toLowerCase().includes(q) ||
          String(a.dst_ip || '').toLowerCase().includes(q) ||
          String(a.anomaly_type || '').toLowerCase().includes(q) ||
          String(a.protocol || '').toLowerCase().includes(q)
        );
      }
      return true;
    });
  }, [alerts, severityFilter, statusFilter, searchQuery]);

  const openAlertsCount = useMemo(
    () => alerts.filter((a) => ['open', 'new', 'acknowledged'].includes(String(a.status || '').toLowerCase())).length,
    [alerts]
  );

  const protocolChartData = useMemo(() => {
    if (session?.mode === 'live' && Array.isArray(overview.protocol_distribution) && overview.protocol_distribution.length > 0) {
      return overview.protocol_distribution.map((p) => ({
        name: p.protocol,
        value: p.percentage,
        color: PROTOCOL_COLOR_MAP[p.protocol] || PROTOCOL_COLOR_MAP.OTHER,
      }));
    }
    return DEFAULT_PROTOCOL_DIST;
  }, [session, overview.protocol_distribution]);

  if (!session) {
    return (
      <LoginScreen
        apiBaseUrl={apiBaseUrl}
        setApiBaseUrl={setApiBaseUrl}
        onAuthenticated={(s) => setSession(s)}
      />
    );
  }

  const navItems = [
    { id: 'overview', label: 'Overview', icon: Activity },
    { id: 'traffic', label: 'Live Traffic & Nodes', icon: Radio },
    { id: 'alerts', label: 'Security Alerts', icon: ShieldAlert, badge: openAlertsCount },
    { id: 'anomalies', label: 'ML Anomalies', icon: Zap },
    { id: 'performance', label: 'Performance & QoS', icon: Gauge },
    { id: 'edge', label: 'Edge Node', icon: Cpu },
    { id: 'api', label: 'API Connection', icon: Plug },
  ];

  const ramPct = edgeHealth.ram_total_gb > 0 ? Math.round((edgeHealth.ram_used_gb / edgeHealth.ram_total_gb) * 100) : 0;

  return (
    <div className="min-h-screen bg-[#0B0D11] text-slate-200 flex">
      {/* SIDEBAR */}
      <aside className="w-60 bg-[#12151C] border-r border-[#232936] flex flex-col shrink-0">
        <div className="h-14 px-4 border-b border-[#232936] flex items-center gap-2.5">
          <div className="w-7 h-7 rounded bg-blue-600/15 border border-blue-500/30 flex items-center justify-center">
            <ShieldAlert className="w-4 h-4 text-blue-400" />
          </div>
          <div className="leading-tight">
            <div className="text-sm font-semibold text-slate-100">NetGuard-Lite</div>
            <div className="text-[11px] text-slate-500">Lab SPAN Monitor</div>
          </div>
        </div>

        <nav className="flex-1 p-3 space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                className={`w-full flex items-center justify-between px-3 py-2 rounded text-sm transition-colors cursor-pointer ${
                  active
                    ? 'bg-[#171B24] text-slate-100 border border-[#2A3142]'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-[#171B24]/60 border border-transparent'
                }`}
              >
                <span className="flex items-center gap-2.5">
                  <Icon className={`w-4 h-4 ${active ? 'text-blue-400' : 'text-slate-500'}`} />
                  {item.label}
                </span>
                {item.badge > 0 && (
                  <span className="px-1.5 py-0.5 text-[11px] font-mono rounded bg-red-500/15 text-red-400 border border-red-500/25">
                    {item.badge}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        {/* Compact Edge Status */}
        <div className="p-3 border-t border-[#232936] space-y-2.5">
          <div className="bg-[#0B0D11] border border-[#232936] rounded p-2.5 text-xs">
            <div className="flex items-center justify-between text-slate-400 mb-1.5">
              <span className="font-medium text-slate-300 truncate">{edgeHealth.hostname}</span>
              <span className="font-mono text-emerald-400">{edgeHealth.temp_celsius}°C</span>
            </div>
            <div className="flex justify-between text-[11px] text-slate-400 tabular-nums">
              <span>CPU {edgeHealth.cpu_usage_pct}%</span>
              <span>RAM {edgeHealth.ram_used_gb}/{edgeHealth.ram_total_gb} GB</span>
            </div>
            <div className="w-full h-1.5 bg-[#171B24] rounded mt-1.5 overflow-hidden">
              <div className="h-full bg-blue-500" style={{ width: `${ramPct}%` }} />
            </div>
          </div>

          <div className="flex items-center justify-between px-1">
            <div className="text-xs truncate">
              <div className="text-slate-200 font-medium truncate">{session.user?.username}</div>
              <div className="text-[11px] text-slate-500 truncate">{session.mode === 'live' ? 'Live FastAPI' : 'Local Preview'}</div>
            </div>
            <button
              onClick={() => setSession(null)}
              title="Sign Out"
              className="p-1.5 rounded text-slate-400 hover:text-red-400 hover:bg-[#171B24] cursor-pointer"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* MAIN CONTENT */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* TOP HEADER */}
        <header className="h-14 bg-[#12151C] border-b border-[#232936] px-6 flex items-center justify-between shrink-0">
          <div className="flex items-center gap-3">
            <h2 className="text-sm font-semibold text-slate-100">
              {navItems.find((n) => n.id === activeTab)?.label}
            </h2>
            <span className="text-xs text-slate-500 font-mono hidden sm:inline">
              {overview.span_interface}
            </span>
          </div>

          <div className="flex items-center gap-3 text-xs">
            <div className="flex items-center gap-2 px-2.5 py-1 rounded bg-[#0B0D11] border border-[#232936] font-mono">
              <span
                className={`w-2 h-2 rounded-full ${
                  connectionState === 'connected'
                    ? 'bg-emerald-400'
                    : connectionState === 'preview'
                    ? 'bg-amber-400'
                    : 'bg-red-500'
                }`}
              />
              <span className="text-slate-300">
                {connectionState === 'connected'
                  ? `FastAPI Live (${transport.toUpperCase()})`
                  : connectionState === 'preview'
                  ? 'Local Preview'
                  : 'API Unreachable'}
              </span>
            </div>

            <div className="hidden md:flex items-center gap-1.5 text-slate-400 font-mono">
              <Clock className="w-3.5 h-3.5" />
              <span>Sync {lastSync}</span>
            </div>

            {session.mode === 'live' && (
              <button
                onClick={fetchLiveData}
                className="p-1.5 rounded bg-[#171B24] hover:bg-[#1E2330] border border-[#232936] text-slate-300 cursor-pointer"
                title="Refresh Now"
              >
                <RefreshCw className="w-3.5 h-3.5" />
              </button>
            )}
          </div>
        </header>

        {/* WORKSPACE BODY */}
        <main className="flex-1 p-6 overflow-y-auto space-y-6">
          {/* ===================== OVERVIEW TAB ===================== */}
          {activeTab === 'overview' && (
            <>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
                <MetricCard
                  label="Lab Network Status"
                  value={(overview.status || 'healthy').toUpperCase()}
                  subtext={`${overview.active_pcs} / ${overview.total_pcs} Lab PCs active`}
                  statusColor={
                    overview.status === 'healthy'
                      ? 'text-emerald-400'
                      : overview.status === 'degraded'
                      ? 'text-amber-400'
                      : 'text-red-400'
                  }
                  icon={Wifi}
                />
                <MetricCard
                  label="Live Throughput"
                  value={`${overview.throughput_mbps} Mbps`}
                  subtext={`Switch link cap: ${overview.bandwidth_cap_mbps} Mbps`}
                  icon={Activity}
                />
                <MetricCard
                  label="Avg Latency"
                  value={`${overview.avg_latency_ms} ms`}
                  subtext={`Jitter: ${overview.jitter_ms} ms`}
                  icon={Gauge}
                />
                <MetricCard
                  label="Packet Loss"
                  value={`${overview.packet_loss_pct}%`}
                  subtext="Passive SPAN flow probe"
                  statusColor={overview.packet_loss_pct > 1 ? 'text-amber-400' : 'text-slate-100'}
                  icon={Server}
                />
                <MetricCard
                  label="Open Alerts"
                  value={openAlertsCount}
                  subtext={`${alerts.filter((a) => String(a.severity).toLowerCase() === 'critical' && String(a.status).toLowerCase() === 'open').length} critical unresolved`}
                  statusColor={openAlertsCount > 0 ? 'text-red-400' : 'text-emerald-400'}
                  icon={ShieldAlert}
                />
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
                <div className="lg:col-span-2 bg-[#12151C] border border-[#232936] rounded-md p-4">
                  <div className="flex items-center justify-between mb-4">
                    <div>
                      <h3 className="text-sm font-medium text-slate-100">Lab Switch Throughput (Mbps)</h3>
                      <p className="text-xs text-slate-400">Aggregated flow rate observed on mirrored SPAN port</p>
                    </div>
                    <span className="text-xs font-mono text-slate-400">Window: Live</span>
                  </div>
                  <div className="h-64">
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart data={timeSeries}>
                        <defs>
                          <linearGradient id="tpFill" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="5%" stopColor="#3B82F6" stopOpacity={0.28} />
                            <stop offset="95%" stopColor="#3B82F6" stopOpacity={0} />
                          </linearGradient>
                        </defs>
                        <CartesianGrid strokeDasharray="3 3" stroke="#1E2430" />
                        <XAxis dataKey="timestamp" stroke="#64748B" tick={{ fontSize: 11 }} />
                        <YAxis stroke="#64748B" tick={{ fontSize: 11 }} />
                        <Tooltip
                          contentStyle={{ backgroundColor: '#12151C', borderColor: '#232936', fontSize: '12px' }}
                        />
                        <Area
                          type="monotone"
                          dataKey="throughput_mbps"
                          name="Throughput (Mbps)"
                          stroke="#3B82F6"
                          strokeWidth={2}
                          fill="url(#tpFill)"
                          isAnimationActive={false}
                        />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div className="bg-[#12151C] border border-[#232936] rounded-md p-4 flex flex-col">
                  <h3 className="text-sm font-medium text-slate-100">Protocol Distribution</h3>
                  <p className="text-xs text-slate-400 mb-2">Flow share by L4/L7 protocol</p>
                  <div className="h-44">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={protocolChartData}
                          dataKey="value"
                          nameKey="name"
                          cx="50%"
                          cy="50%"
                          innerRadius={45}
                          outerRadius={68}
                          paddingAngle={2}
                          isAnimationActive={false}
                        >
                          {protocolChartData.map((entry) => (
                            <Cell key={entry.name} fill={entry.color} />
                          ))}
                        </Pie>
                        <Tooltip contentStyle={{ backgroundColor: '#12151C', borderColor: '#232936', fontSize: '12px' }} />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                  <div className="space-y-1.5 mt-2">
                    {protocolChartData.map((p) => (
                      <div key={p.name} className="flex items-center justify-between text-xs">
                        <span className="flex items-center gap-2 text-slate-300">
                          <span className="w-2.5 h-2.5 rounded-sm" style={{ backgroundColor: p.color }} />
                          {p.name}
                        </span>
                        <span className="font-mono text-slate-400">{p.value}%</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              <div className="bg-[#12151C] border border-[#232936] rounded-md">
                <div className="px-4 py-3 border-b border-[#232936] flex items-center justify-between">
                  <h3 className="text-sm font-medium text-slate-100">Recent ML-Detected Anomalies</h3>
                  <button
                    onClick={() => setActiveTab('alerts')}
                    className="text-xs text-blue-400 hover:text-blue-300 flex items-center gap-1 cursor-pointer"
                  >
                    View all alerts <ChevronRight className="w-3.5 h-3.5" />
                  </button>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-[#171B24] text-slate-400 uppercase tracking-wider border-b border-[#232936]">
                      <tr>
                        <th className="px-4 py-2.5">Timestamp</th>
                        <th className="px-4 py-2.5">Source IP</th>
                        <th className="px-4 py-2.5">Anomaly Type</th>
                        <th className="px-4 py-2.5">Severity</th>
                        <th className="px-4 py-2.5">Confidence</th>
                        <th className="px-4 py-2.5">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#232936]">
                      {alerts.slice(0, 5).map((a) => (
                        <tr
                          key={a.id}
                          onClick={() => {
                            setSelectedAlert(a);
                            setActiveTab('alerts');
                          }}
                          className="hover:bg-[#171B24]/70 cursor-pointer"
                        >
                          <td className="px-4 py-2.5 font-mono text-slate-400">{a.timestamp}</td>
                          <td className="px-4 py-2.5 font-mono text-slate-200">{a.src_ip}</td>
                          <td className="px-4 py-2.5 text-slate-200 font-medium">{a.anomaly_type}</td>
                          <td className="px-4 py-2.5"><SeverityBadge severity={a.severity} /></td>
                          <td className="px-4 py-2.5 font-mono text-slate-300">{((a.confidence_score || 0.85) * 100).toFixed(0)}%</td>
                          <td className="px-4 py-2.5"><StatusBadge status={a.status} /></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </>
          )}

          {/* ===================== LIVE TRAFFIC & NODES TAB ===================== */}
          {activeTab === 'traffic' && (
            <LiveTraffic
              apiBaseUrl={apiBaseUrl}
              token={session.token}
              isLiveMode={session.mode === 'live'}
            />
          )}

          {/* ===================== SECURITY ALERTS TAB ===================== */}
          {activeTab === 'alerts' && (
            <div className="space-y-4">
              <div className="bg-[#12151C] border border-[#232936] rounded-md p-3 flex flex-wrap items-center justify-between gap-3">
                <div className="flex flex-wrap items-center gap-2.5">
                  <div className="relative">
                    <Search className="w-3.5 h-3.5 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
                    <input
                      type="text"
                      value={searchQuery}
                      onChange={(e) => setSearchQuery(e.target.value)}
                      placeholder="Search IP, ID, protocol, anomaly..."
                      className="bg-[#0B0D11] border border-[#232936] rounded pl-8 pr-3 py-1.5 text-xs text-slate-200 w-64 focus:outline-none focus:border-blue-500"
                    />
                  </div>
                  <select
                    value={severityFilter}
                    onChange={(e) => setSeverityFilter(e.target.value)}
                    className="bg-[#0B0D11] border border-[#232936] rounded px-2.5 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-blue-500"
                  >
                    <option value="all">All Severities</option>
                    <option value="critical">Critical</option>
                    <option value="warning">Warning</option>
                    <option value="info">Info</option>
                  </select>
                  <select
                    value={statusFilter}
                    onChange={(e) => setStatusFilter(e.target.value)}
                    className="bg-[#0B0D11] border border-[#232936] rounded px-2.5 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-blue-500"
                  >
                    <option value="all">All Statuses</option>
                    <option value="open">Open</option>
                    <option value="acknowledged">Acknowledged</option>
                    <option value="resolved">Resolved</option>
                    <option value="false_positive">False Positive</option>
                  </select>
                </div>

                <button
                  onClick={exportAlertsCsv}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded bg-[#171B24] hover:bg-[#1E2330] border border-[#232936] text-xs text-slate-200 cursor-pointer"
                >
                  <Download className="w-3.5 h-3.5" />
                  Export CSV
                </button>
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
                <div className={`${selectedAlert ? 'lg:col-span-2' : 'lg:col-span-3'} bg-[#12151C] border border-[#232936] rounded-md overflow-hidden`}>
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead className="bg-[#171B24] text-slate-400 uppercase tracking-wider border-b border-[#232936]">
                        <tr>
                          <th className="px-4 py-2.5">Alert ID</th>
                          <th className="px-4 py-2.5">Timestamp</th>
                          <th className="px-4 py-2.5">Source &rarr; Dest</th>
                          <th className="px-4 py-2.5">Protocol</th>
                          <th className="px-4 py-2.5">Anomaly Type</th>
                          <th className="px-4 py-2.5">Severity</th>
                          <th className="px-4 py-2.5">Status</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[#232936]">
                        {filteredAlerts.length === 0 ? (
                          <tr>
                            <td colSpan={7} className="px-4 py-8 text-center text-slate-500">
                              No alerts match the current filters.
                            </td>
                          </tr>
                        ) : (
                          filteredAlerts.map((a) => (
                            <tr
                              key={a.id}
                              onClick={() => setSelectedAlert(a)}
                              className={`cursor-pointer ${
                                selectedAlert?.id === a.id ? 'bg-blue-500/10' : 'hover:bg-[#171B24]/70'
                              }`}
                            >
                              <td className="px-4 py-2.5 font-mono text-slate-300">{a.display_id || a.id}</td>
                              <td className="px-4 py-2.5 font-mono text-slate-400">{a.timestamp}</td>
                              <td className="px-4 py-2.5 font-mono text-slate-200">
                                {a.src_ip} &rarr; {a.dst_ip}
                              </td>
                              <td className="px-4 py-2.5 font-mono text-slate-300">{a.protocol}</td>
                              <td className="px-4 py-2.5 text-slate-100 font-medium">{a.anomaly_type}</td>
                              <td className="px-4 py-2.5"><SeverityBadge severity={a.severity} /></td>
                              <td className="px-4 py-2.5"><StatusBadge status={a.status} /></td>
                            </tr>
                          ))
                        )}
                      </tbody>
                    </table>
                  </div>
                </div>

                {selectedAlert && (
                  <div className="bg-[#12151C] border border-[#232936] rounded-md p-4 flex flex-col justify-between space-y-4">
                    <div>
                      <div className="flex items-start justify-between pb-3 mb-3 border-b border-[#232936]">
                        <div>
                          <div className="text-xs font-mono text-slate-400">{selectedAlert.display_id || selectedAlert.id}</div>
                          <h3 className="text-sm font-semibold text-slate-100 mt-0.5">{selectedAlert.anomaly_type}</h3>
                        </div>
                        <button
                          onClick={() => setSelectedAlert(null)}
                          className="p-1 text-slate-400 hover:text-slate-200 cursor-pointer"
                        >
                          <X className="w-4 h-4" />
                        </button>
                      </div>

                      <div className="space-y-2.5 text-xs">
                        <div className="flex justify-between">
                          <span className="text-slate-400">Severity</span>
                          <SeverityBadge severity={selectedAlert.severity} />
                        </div>
                        <div className="flex justify-between">
                          <span className="text-slate-400">Workflow Status</span>
                          <StatusBadge status={selectedAlert.status} />
                        </div>
                        <div className="flex justify-between">
                          <span className="text-slate-400">Source Endpoint</span>
                          <span className="font-mono text-slate-200">{selectedAlert.src_ip}:{selectedAlert.src_port}</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-slate-400">Destination Endpoint</span>
                          <span className="font-mono text-slate-200">{selectedAlert.dst_ip}:{selectedAlert.dst_port}</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-slate-400">Protocol</span>
                          <span className="font-mono text-slate-200">{selectedAlert.protocol}</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-slate-400">ML Confidence</span>
                          <span className="font-mono text-slate-200">{((selectedAlert.confidence_score || 0.85) * 100).toFixed(1)}%</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-slate-400">Flow Volume</span>
                          <span className="font-mono text-slate-200">
                            {selectedAlert.flow_packets || 0} pkts / {((selectedAlert.flow_bytes || 0) / 1024).toFixed(1)} KB
                          </span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-slate-400">Detector Model</span>
                          <span className="font-mono text-slate-300">{selectedAlert.model}</span>
                        </div>
                        {selectedAlert.description && (
                          <div className="pt-2 border-t border-[#232936] text-slate-400 leading-relaxed">
                            {selectedAlert.description}
                          </div>
                        )}
                      </div>
                    </div>

                    <div className="pt-3 border-t border-[#232936] space-y-2">
                      <div className="text-[11px] uppercase tracking-wider text-slate-500">
                        Triage Actions (PATCH /api/alerts/{selectedAlert.id})
                      </div>
                      <div className="grid grid-cols-3 gap-2">
                        <button
                          onClick={() => updateAlertStatus(selectedAlert.id, 'acknowledged')}
                          className="px-2 py-1.5 rounded bg-amber-500/10 hover:bg-amber-500/20 border border-amber-500/30 text-amber-300 text-xs cursor-pointer"
                        >
                          Acknowledge
                        </button>
                        <button
                          onClick={() => updateAlertStatus(selectedAlert.id, 'resolved')}
                          className="px-2 py-1.5 rounded bg-emerald-500/10 hover:bg-emerald-500/20 border border-emerald-500/30 text-emerald-300 text-xs cursor-pointer"
                        >
                          Resolve
                        </button>
                        <button
                          onClick={() => updateAlertStatus(selectedAlert.id, 'false_positive')}
                          className="px-2 py-1.5 rounded bg-slate-500/10 hover:bg-slate-500/20 border border-slate-500/30 text-slate-300 text-xs cursor-pointer"
                        >
                          False Pos.
                        </button>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* ===================== ML ANOMALIES TAB ===================== */}
          {activeTab === 'anomalies' && (
            <AnomalyDetection
              apiBaseUrl={apiBaseUrl}
              token={session.token}
              isLiveMode={session.mode === 'live'}
            />
          )}

          {/* ===================== PERFORMANCE & QOS TAB ===================== */}
          {activeTab === 'performance' && (
            <div className="space-y-4">
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                <div className="bg-[#12151C] border border-[#232936] rounded-md p-4">
                  <h3 className="text-sm font-medium text-slate-100">Latency &amp; Jitter Trend (ms)</h3>
                  <p className="text-xs text-slate-400 mb-4">Gateway round-trip time and delay variance</p>
                  <div className="h-60">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={timeSeries}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#1E2430" />
                        <XAxis dataKey="timestamp" stroke="#64748B" tick={{ fontSize: 11 }} />
                        <YAxis stroke="#64748B" tick={{ fontSize: 11 }} />
                        <Tooltip contentStyle={{ backgroundColor: '#12151C', borderColor: '#232936', fontSize: '12px' }} />
                        <Line type="monotone" dataKey="latency_ms" name="Latency (ms)" stroke="#3B82F6" strokeWidth={2} dot={false} isAnimationActive={false} />
                        <Line type="monotone" dataKey="jitter_ms" name="Jitter (ms)" stroke="#F59E0B" strokeWidth={2} dot={false} isAnimationActive={false} />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div className="bg-[#12151C] border border-[#232936] rounded-md p-4">
                  <h3 className="text-sm font-medium text-slate-100">Packet Loss (%)</h3>
                  <p className="text-xs text-slate-400 mb-4">Congestion indicator across lab switch segment</p>
                  <div className="h-60">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={timeSeries}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#1E2430" />
                        <XAxis dataKey="timestamp" stroke="#64748B" tick={{ fontSize: 11 }} />
                        <YAxis stroke="#64748B" tick={{ fontSize: 11 }} />
                        <Tooltip contentStyle={{ backgroundColor: '#12151C', borderColor: '#232936', fontSize: '12px' }} />
                        <Bar dataKey="packet_loss_pct" name="Packet Loss (%)" fill="#EF4444" radius={[2, 2, 0, 0]} isAnimationActive={false} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              </div>

              <div className="bg-[#12151C] border border-[#232936] rounded-md">
                <div className="px-4 py-3 border-b border-[#232936]">
                  <h3 className="text-sm font-medium text-slate-100">QoS Traffic Classification &amp; Congestion Status</h3>
                  <p className="text-xs text-slate-400">Read-only visibility from SPAN flow analysis (enforcement subject to managed switch permissions)</p>
                </div>
                <table className="w-full text-left text-xs">
                  <thead className="bg-[#171B24] text-slate-400 uppercase tracking-wider border-b border-[#232936]">
                    <tr>
                      <th className="px-4 py-2.5">Traffic Class</th>
                      <th className="px-4 py-2.5">Bandwidth Share</th>
                      <th className="px-4 py-2.5">Avg Latency</th>
                      <th className="px-4 py-2.5">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#232936]">
                    {QOS_CLASSES.map((q) => (
                      <tr key={q.queue}>
                        <td className="px-4 py-2.5 text-slate-200 font-medium">{q.queue}</td>
                        <td className="px-4 py-2.5 font-mono text-slate-300">{q.share}%</td>
                        <td className="px-4 py-2.5 font-mono text-slate-300">{q.avg_latency_ms} ms</td>
                        <td className="px-4 py-2.5">
                          <span className={`px-2 py-0.5 rounded border text-xs ${
                            q.status === 'Optimal'
                              ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/25'
                              : q.status === 'Monitored'
                              ? 'bg-sky-500/10 text-sky-400 border-sky-500/25'
                              : 'bg-amber-500/10 text-amber-400 border-amber-500/25'
                          }`}>
                            {q.status}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* ===================== EDGE NODE TAB ===================== */}
          {activeTab === 'edge' && (
            <div className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                <MetricCard
                  label="Edge CPU Load"
                  value={`${edgeHealth.cpu_usage_pct}%`}
                  subtext={`${edgeHealth.cpu_cores?.length || 4}-core host`}
                  icon={Cpu}
                />
                <MetricCard
                  label="Memory Usage"
                  value={`${edgeHealth.ram_used_gb} / ${edgeHealth.ram_total_gb} GB`}
                  subtext={`${ramPct}% allocated`}
                  icon={Server}
                />
                <MetricCard
                  label="ML Detection Latency"
                  value={`${edgeHealth.ml_inference_latency_ms} ms`}
                  subtext="scikit-learn flow inference"
                  icon={Activity}
                />
                <MetricCard
                  label="Host Temperature"
                  value={`${edgeHealth.temp_celsius} °C`}
                  subtext={`Drop rate: ${edgeHealth.dropped_packets_pct}%`}
                  statusColor={edgeHealth.temp_celsius > 70 ? 'text-amber-400' : 'text-emerald-400'}
                  icon={Gauge}
                />
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                <div className="bg-[#12151C] border border-[#232936] rounded-md p-4 space-y-3">
                  <h3 className="text-sm font-medium text-slate-100">Hardware &amp; Capture Telemetry</h3>
                  <div className="divide-y divide-[#232936] text-xs">
                    {[
                      ['Device Model', edgeHealth.device_model],
                      ['Hostname', edgeHealth.hostname],
                      ['Operating System', edgeHealth.os],
                      ['Uptime', edgeHealth.uptime],
                      ['Capture Engine', edgeHealth.capture_engine],
                      ['Throughput Rate', `${edgeHealth.packets_per_sec} packets/sec`],
                    ].map(([k, v]) => (
                      <div key={k} className="py-2.5 flex justify-between">
                        <span className="text-slate-400">{k}</span>
                        <span className="font-mono text-slate-200">{v}</span>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="bg-[#12151C] border border-[#232936] rounded-md p-4 space-y-3">
                  <h3 className="text-sm font-medium text-slate-100">ML Model Evaluation Metrics</h3>
                  <p className="text-xs text-slate-400">Latest controlled lab benchmark scores reported by FastAPI</p>
                  <div className="grid grid-cols-2 gap-3 pt-2">
                    <div className="bg-[#0B0D11] border border-[#232936] rounded p-3">
                      <div className="text-xs text-slate-400">Precision</div>
                      <div className="text-xl font-mono text-slate-100 mt-1">{(edgeHealth.evaluation.precision * 100).toFixed(1)}%</div>
                    </div>
                    <div className="bg-[#0B0D11] border border-[#232936] rounded p-3">
                      <div className="text-xs text-slate-400">Recall</div>
                      <div className="text-xl font-mono text-slate-100 mt-1">{(edgeHealth.evaluation.recall * 100).toFixed(1)}%</div>
                    </div>
                    <div className="bg-[#0B0D11] border border-[#232936] rounded p-3">
                      <div className="text-xs text-slate-400">F1-Score</div>
                      <div className="text-xl font-mono text-blue-400 mt-1">{(edgeHealth.evaluation.f1_score * 100).toFixed(1)}%</div>
                    </div>
                    <div className="bg-[#0B0D11] border border-[#232936] rounded p-3">
                      <div className="text-xs text-slate-400">False Positive Rate</div>
                      <div className="text-xl font-mono text-emerald-400 mt-1">{(edgeHealth.evaluation.false_positive_rate * 100).toFixed(2)}%</div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* ===================== API CONNECTION TAB ===================== */}
          {activeTab === 'api' && (
            <div className="space-y-4">
              <div className="bg-[#12151C] border border-[#232936] rounded-md p-4 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <h3 className="text-sm font-medium text-slate-100">FastAPI Backend Configuration</h3>
                    <p className="text-xs text-slate-400">Configure REST polling or WebSocket live streaming to your FastAPI + PostgreSQL/SQLite server</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => setSession((prev) => ({ ...prev, mode: prev.mode === 'live' ? 'preview' : 'live' }))}
                      className="px-3 py-1.5 rounded bg-blue-600 hover:bg-blue-500 text-white text-xs font-medium cursor-pointer"
                    >
                      Switch to {session.mode === 'live' ? 'Local Preview' : 'Live FastAPI'}
                    </button>
                    <button
                      onClick={testAllEndpoints}
                      disabled={testingEndpoints}
                      className="px-3 py-1.5 rounded bg-[#171B24] hover:bg-[#1E2330] border border-[#232936] text-slate-200 text-xs font-medium cursor-pointer"
                    >
                      {testingEndpoints ? 'Testing...' : 'Test Endpoints'}
                    </button>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div>
                    <label className="block text-xs text-slate-400 mb-1">Base URL (blank = Vite proxy)</label>
                    <input
                      type="text"
                      value={apiBaseUrl}
                      onChange={(e) => setApiBaseUrl(e.target.value)}
                      placeholder="Same-origin (/api -> 127.0.0.1:8000)"
                      className="w-full bg-[#0B0D11] border border-[#232936] rounded px-3 py-1.5 text-xs font-mono text-slate-200 focus:outline-none focus:border-blue-500"
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-slate-400 mb-1">Transport Mode</label>
                    <select
                      value={transport}
                      onChange={(e) => setTransport(e.target.value)}
                      className="w-full bg-[#0B0D11] border border-[#232936] rounded px-3 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-blue-500"
                    >
                      <option value="rest">REST Polling (HTTP GET)</option>
                      <option value="ws">WebSocket Stream (/ws/live)</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs text-slate-400 mb-1">Polling Interval</label>
                    <select
                      value={pollIntervalMs}
                      onChange={(e) => setPollIntervalMs(Number(e.target.value))}
                      className="w-full bg-[#0B0D11] border border-[#232936] rounded px-3 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-blue-500"
                    >
                      <option value={2000}>2 seconds</option>
                      <option value={3000}>3 seconds</option>
                      <option value={5000}>5 seconds</option>
                      <option value={10000}>10 seconds</option>
                    </select>
                  </div>
                </div>

                {Object.keys(endpointResults).length > 0 && (
                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2 pt-2">
                    {Object.entries(endpointResults).map(([path, res]) => (
                      <div key={path} className="bg-[#0B0D11] border border-[#232936] rounded p-2.5 text-xs flex items-center justify-between">
                        <span className="font-mono text-slate-300 truncate pr-2">{path.split('?')[0]}</span>
                        <span className={`font-mono shrink-0 flex items-center gap-1 ${res.ok ? 'text-emerald-400' : 'text-red-400'}`}>
                          {res.ok ? <Check className="w-3.5 h-3.5" /> : <XCircle className="w-3.5 h-3.5" />}
                          {res.status} {res.ok ? `(${res.latencyMs}ms)` : ''}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="bg-[#12151C] border border-[#232936] rounded-md">
                <div className="px-4 py-3 border-b border-[#232936] flex items-center gap-2">
                  <FileCode2 className="w-4 h-4 text-slate-400" />
                  <h3 className="text-sm font-medium text-slate-100">FastAPI Endpoint Contracts (JSON Schemas)</h3>
                </div>
                <div className="divide-y divide-[#232936]">
                  {API_CONTRACTS.map((c) => {
                    const isOpen = expandedContract === c.path;
                    return (
                      <div key={c.path}>
                        <button
                          onClick={() => setExpandedContract(isOpen ? null : c.path)}
                          className="w-full px-4 py-3 flex items-center justify-between hover:bg-[#171B24]/60 text-left cursor-pointer"
                        >
                          <div className="flex items-center gap-3 min-w-0">
                            <span className="px-2 py-0.5 text-[11px] font-mono rounded bg-[#171B24] border border-[#2A3142] text-blue-400 shrink-0">
                              {c.method}
                            </span>
                            <span className="font-mono text-xs text-slate-200 truncate">{c.path}</span>
                            <span className="text-xs text-slate-500 hidden md:inline truncate">&mdash; {c.desc}</span>
                          </div>
                          {isOpen ? <ChevronDown className="w-4 h-4 text-slate-500" /> : <ChevronRight className="w-4 h-4 text-slate-500" />}
                        </button>
                        {isOpen && (
                          <div className="px-4 pb-4">
                            <pre className="bg-[#0B0D11] border border-[#232936] rounded p-3 text-[11px] font-mono text-slate-300 overflow-x-auto">
                              {JSON.stringify(c.sample, null, 2)}
                            </pre>
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
