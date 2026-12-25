import React, { useState, useEffect, useCallback } from 'react';
import { Zap, ShieldAlert, CheckCircle2, Eye, XCircle, RefreshCw } from 'lucide-react';
import { createApiClient } from '../api/client';

const SAMPLE_ANOMALIES = [
  {
    id: 1,
    detected_at: new Date().toISOString(),
    algorithm: 'IsolationForest_v1.2',
    anomaly_score: -0.62,
    is_anomaly: true,
    anomaly_category: 'PORT_SCAN',
    description: 'Sequential TCP SYN probes detected across multiple destination ports.',
    status: 'CONFIRMED',
    feature_snapshot: { src_ip: '192.168.1.20', dst_ip: '192.168.1.5', packets_per_sec: 100.0, syn_ratio: 1.0, model_confidence: 0.96 },
  },
  {
    id: 2,
    detected_at: new Date().toISOString(),
    algorithm: 'IsolationForest_v1.2',
    anomaly_score: -0.412,
    is_anomaly: true,
    anomaly_category: 'TRAFFIC_SPIKE',
    description: 'Sustained outbound UDP bandwidth spike above normal baseline.',
    status: 'UNREVIEWED',
    feature_snapshot: { src_ip: '192.168.1.12', byte_rate: 850000, protocol: 'UDP', model_confidence: 0.89 },
  },
];

export const AnomalyDetection = ({ apiBaseUrl, token, isLiveMode }) => {
  const [anomalies, setAnomalies] = useState([]);
  const [selectedAnomaly, setSelectedAnomaly] = useState(null);
  const [loading, setLoading] = useState(true);

  const fetchAnomalies = useCallback(async () => {
    if (!isLiveMode) {
      setAnomalies(SAMPLE_ANOMALIES);
      setSelectedAnomaly((prev) => prev || SAMPLE_ANOMALIES[0]);
      setLoading(false);
      return;
    }

    setLoading(true);
    try {
      const client = createApiClient(apiBaseUrl, token);
      const res = await client.get('/anomalies', { params: { limit: 50 } });
      const items = Array.isArray(res.data) ? res.data : [];
      setAnomalies(items);
      if (items.length > 0) {
        setSelectedAnomaly((prev) => {
          if (!prev) return items[0];
          return items.find((i) => i.id === prev.id) || items[0];
        });
      }
    } catch (err) {
      console.error('Failed to fetch anomalies:', err);
    } finally {
      setLoading(false);
    }
  }, [apiBaseUrl, token, isLiveMode]);

  useEffect(() => {
    fetchAnomalies();
  }, [fetchAnomalies]);

  const updateStatus = async (anomalyId, newStatus) => {
    setAnomalies((prev) => prev.map((a) => (a.id === anomalyId ? { ...a, status: newStatus } : a)));
    if (selectedAnomaly?.id === anomalyId) {
      setSelectedAnomaly((prev) => (prev ? { ...prev, status: newStatus } : null));
    }
    if (isLiveMode) {
      try {
        const client = createApiClient(apiBaseUrl, token);
        await client.patch(`/anomalies/${anomalyId}/status`, { status: newStatus });
      } catch (err) {
        console.error('Failed to update anomaly status:', err);
      }
    }
  };

  const statusPill = (st) => {
    const val = (st || 'UNREVIEWED').toUpperCase();
    if (val === 'CONFIRMED') return 'bg-red-500/10 text-red-400 border-red-500/30';
    if (val === 'FALSE_POSITIVE') return 'bg-slate-500/15 text-slate-300 border-slate-500/30';
    return 'bg-amber-500/10 text-amber-300 border-amber-500/30';
  };

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="bg-[#12151C] border border-[#232936] rounded-md p-4 flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 text-purple-400 text-xs font-medium uppercase tracking-wider mb-1">
            <Zap className="w-3.5 h-3.5" />
            <span>Isolation Forest Unsupervised Engine</span>
          </div>
          <h3 className="text-sm font-semibold text-slate-100">ML Anomaly Detections &amp; Feature Inspector</h3>
          <p className="text-xs text-slate-400 mt-0.5">
            Inspect raw Isolation Forest decision scores, extracted flow features, and confirm or dismiss detections.
          </p>
        </div>

        <button
          onClick={fetchAnomalies}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded bg-[#171B24] hover:bg-[#1E2330] border border-[#232936] text-xs text-slate-200 cursor-pointer"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          Refresh
        </button>
      </div>

      {/* Split Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 bg-[#12151C] border border-[#232936] rounded-md overflow-hidden">
          <div className="px-4 py-3 border-b border-[#232936] flex items-center justify-between">
            <span className="text-sm font-medium text-slate-100">Detected Anomalies ({anomalies.length})</span>
            <span className="text-xs text-slate-400">Select a row to inspect features</span>
          </div>
          <div className="divide-y divide-[#232936] max-h-[540px] overflow-y-auto">
            {anomalies.length === 0 ? (
              <div className="p-8 text-center text-xs text-slate-500">No anomalies recorded yet.</div>
            ) : (
              anomalies.map((anom) => (
                <div
                  key={anom.id}
                  onClick={() => setSelectedAnomaly(anom)}
                  className={`p-3.5 cursor-pointer flex items-center justify-between transition-colors ${
                    selectedAnomaly?.id === anom.id ? 'bg-blue-500/10' : 'hover:bg-[#171B24]/70'
                  }`}
                >
                  <div className="space-y-1 min-w-0 pr-4">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="px-2 py-0.5 text-[11px] font-mono rounded bg-purple-500/15 text-purple-300 border border-purple-500/30">
                        Score: {anom.anomaly_score}
                      </span>
                      <span className="text-xs font-mono text-slate-200 font-medium">{anom.anomaly_category}</span>
                      <span className={`px-2 py-0.5 text-[11px] rounded border ${statusPill(anom.status)}`}>
                        {anom.status}
                      </span>
                    </div>
                    <p className="text-xs text-slate-400 truncate">
                      {anom.description || 'Outlier network flow detected by Isolation Forest'}
                    </p>
                    <div className="text-[11px] font-mono text-slate-500">
                      {anom.algorithm} &bull; {new Date(anom.detected_at || anom.timestamp).toLocaleString()}
                    </div>
                  </div>
                  <Eye className="w-4 h-4 text-slate-500 shrink-0" />
                </div>
              ))
            )}
          </div>
        </div>

        {/* Feature Inspector */}
        <div className="bg-[#12151C] border border-[#232936] rounded-md p-4 flex flex-col justify-between space-y-4">
          <div>
            <div className="flex items-center gap-2 pb-3 mb-3 border-b border-[#232936]">
              <ShieldAlert className="w-4 h-4 text-purple-400" />
              <h4 className="text-sm font-semibold text-slate-100">Feature Snapshot Inspector</h4>
            </div>

            {selectedAnomaly ? (
              <div className="space-y-3 text-xs">
                <div className="bg-[#0B0D11] border border-[#232936] rounded p-3">
                  <div className="text-[11px] uppercase tracking-wider text-purple-400 mb-1">
                    {selectedAnomaly.anomaly_category}
                  </div>
                  <p className="text-slate-300 leading-relaxed">
                    {selectedAnomaly.description || 'Anomalous flow vector isolated from baseline.'}
                  </p>
                </div>

                <div>
                  <div className="text-slate-400 font-medium mb-1.5">Extracted ML Feature Vector</div>
                  {selectedAnomaly.feature_snapshot ? (
                    <div className="space-y-1.5 font-mono">
                      {Object.entries(selectedAnomaly.feature_snapshot).map(([k, v]) => (
                        <div
                          key={k}
                          className="flex justify-between bg-[#0B0D11] border border-[#232936] rounded px-2.5 py-1.5"
                        >
                          <span className="text-slate-400">{k}</span>
                          <span className="text-purple-300 font-medium">{String(v)}</span>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="text-slate-500">No feature snapshot stored.</div>
                  )}
                </div>
              </div>
            ) : (
              <div className="text-xs text-slate-500">Select an anomaly record to inspect its features.</div>
            )}
          </div>

          {selectedAnomaly && (
            <div className="pt-3 border-t border-[#232936] space-y-2">
              <div className="text-[11px] uppercase tracking-wider text-slate-500">
                Label Detection (PATCH /api/anomalies/{selectedAnomaly.id}/status)
              </div>
              <div className="grid grid-cols-2 gap-2">
                <button
                  onClick={() => updateStatus(selectedAnomaly.id, 'CONFIRMED')}
                  className="px-2.5 py-1.5 rounded bg-red-500/10 hover:bg-red-500/20 border border-red-500/30 text-red-300 text-xs flex items-center justify-center gap-1 cursor-pointer"
                >
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  Confirm Threat
                </button>
                <button
                  onClick={() => updateStatus(selectedAnomaly.id, 'FALSE_POSITIVE')}
                  className="px-2.5 py-1.5 rounded bg-slate-500/10 hover:bg-slate-500/20 border border-slate-500/30 text-slate-300 text-xs flex items-center justify-center gap-1 cursor-pointer"
                >
                  <XCircle className="w-3.5 h-3.5" />
                  False Positive
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
