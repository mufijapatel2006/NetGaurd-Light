import React, { useState, useEffect, useCallback } from 'react';
import { Search, Filter, Radio, Server, ArrowUpRight, RefreshCw } from 'lucide-react';
import { createApiClient } from '../api/client';

const SAMPLE_FLOWS = [
  { id: 1, timestamp: new Date().toISOString(), src_ip: '192.168.1.10', src_port: 51422, dst_ip: '142.250.190.46', dst_port: 443, protocol: 'TCP', packet_count: 14, byte_count: 12480, duration: 1.2, bytes_per_second: 10400, tcp_flags: 'ACK,PSH' },
  { id: 2, timestamp: new Date().toISOString(), src_ip: '192.168.1.20', src_port: 55101, dst_ip: '192.168.1.5', dst_port: 22, protocol: 'TCP', packet_count: 1, byte_count: 60, duration: 0.01, bytes_per_second: 6000, tcp_flags: 'SYN' },
  { id: 3, timestamp: new Date().toISOString(), src_ip: '192.168.1.11', src_port: 58320, dst_ip: '8.8.8.8', dst_port: 53, protocol: 'UDP', packet_count: 2, byte_count: 148, duration: 0.04, bytes_per_second: 3700, tcp_flags: null },
];

const SAMPLE_NODES = [
  { id: 1, ip_address: '192.168.1.1', hostname: 'lab-gateway', node_type: 'GATEWAY', location: 'Server Rack', is_active: true },
  { id: 2, ip_address: '192.168.1.5', hostname: 'lab-file-server', node_type: 'SERVER', location: 'Server Rack', is_active: true },
  { id: 3, ip_address: '192.168.1.10', hostname: 'lab-pc-01', node_type: 'LAB_PC', location: 'Lab 1 - Row A', is_active: true },
  { id: 4, ip_address: '192.168.1.20', hostname: 'lab-pc-05', node_type: 'LAB_PC', location: 'Lab 1 - Row C', is_active: true },
];

export const LiveTraffic = ({ apiBaseUrl, token, isLiveMode }) => {
  const [flows, setFlows] = useState([]);
  const [nodes, setNodes] = useState([]);
  const [topTalkers, setTopTalkers] = useState([]);
  const [protocolFilter, setProtocolFilter] = useState('');
  const [ipFilter, setIpFilter] = useState('');
  const [loading, setLoading] = useState(true);

  const fetchTrafficAndNodes = useCallback(async () => {
    if (!isLiveMode) {
      setFlows(SAMPLE_FLOWS);
      setNodes(SAMPLE_NODES);
      setTopTalkers([
        { ip_address: '192.168.1.10', flow_count: 42, total_bytes: 524280 },
        { ip_address: '192.168.1.20', flow_count: 18, total_bytes: 12840 },
      ]);
      setLoading(false);
      return;
    }

    setLoading(true);
    try {
      const client = createApiClient(apiBaseUrl, token);
      const [flowRes, nodeRes, talkerRes] = await Promise.all([
        client.get('/traffic', {
          params: {
            limit: 60,
            protocol: protocolFilter || undefined,
            ip: ipFilter.trim() || undefined,
          },
        }),
        client.get('/nodes', { params: { limit: 50 } }),
        client.get('/traffic/top-talkers', { params: { limit: 5 } }),
      ]);
      setFlows(Array.isArray(flowRes.data) ? flowRes.data : []);
      setNodes(Array.isArray(nodeRes.data) ? nodeRes.data : []);
      setTopTalkers(Array.isArray(talkerRes.data) ? talkerRes.data : []);
    } catch (err) {
      console.error('Failed to fetch live traffic/nodes:', err);
    } finally {
      setLoading(false);
    }
  }, [apiBaseUrl, token, isLiveMode, protocolFilter, ipFilter]);

  useEffect(() => {
    fetchTrafficAndNodes();
  }, [fetchTrafficAndNodes]);

  const protoBadgeClass = (proto) => {
    const p = (proto || '').toUpperCase();
    if (p === 'TCP') return 'bg-sky-500/10 text-sky-400 border-sky-500/30';
    if (p === 'UDP') return 'bg-indigo-500/10 text-indigo-400 border-indigo-500/30';
    if (p === 'ICMP') return 'bg-purple-500/10 text-purple-400 border-purple-500/30';
    return 'bg-slate-500/10 text-slate-300 border-slate-500/30';
  };

  return (
    <div className="space-y-4">
      {/* Top Row: Lab Nodes & Top Talkers */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 bg-[#12151C] border border-[#232936] rounded-md p-4">
          <div className="flex items-center justify-between mb-3">
            <div>
              <h3 className="text-sm font-medium text-slate-100 flex items-center gap-2">
                <Server className="w-4 h-4 text-blue-400" />
                Registered Lab Network Nodes ({nodes.length})
              </h3>
              <p className="text-xs text-slate-400">Devices discovered or registered on the SPAN-monitored subnet</p>
            </div>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-2.5">
            {nodes.slice(0, 8).map((n) => (
              <div key={n.id} className="bg-[#0B0D11] border border-[#232936] rounded p-2.5 text-xs">
                <div className="flex items-center justify-between mb-1">
                  <span className="font-mono text-slate-200 font-medium truncate">{n.ip_address}</span>
                  <span className={`w-2 h-2 rounded-full ${n.is_active ? 'bg-emerald-400' : 'bg-slate-600'}`} />
                </div>
                <div className="text-slate-400 truncate">{n.hostname || 'unknown-host'}</div>
                <div className="text-[11px] text-slate-500 mt-1 flex justify-between">
                  <span>{n.node_type}</span>
                  <span className="truncate ml-1">{n.location}</span>
                </div>
              </div>
            ))}
            {nodes.length === 0 && (
              <div className="col-span-4 text-xs text-slate-500 py-4 text-center">No network nodes registered yet.</div>
            )}
          </div>
        </div>

        <div className="bg-[#12151C] border border-[#232936] rounded-md p-4">
          <h3 className="text-sm font-medium text-slate-100 flex items-center gap-2 mb-1">
            <ArrowUpRight className="w-4 h-4 text-amber-400" />
            Top Talkers (By Bytes)
          </h3>
          <p className="text-xs text-slate-400 mb-3">Highest volume source hosts</p>
          <div className="space-y-2">
            {topTalkers.map((t) => (
              <div key={t.ip_address} className="bg-[#0B0D11] border border-[#232936] rounded px-3 py-2 flex items-center justify-between text-xs">
                <div>
                  <div className="font-mono text-slate-200">{t.ip_address}</div>
                  <div className="text-[11px] text-slate-500">{t.flow_count} flows</div>
                </div>
                <span className="font-mono text-blue-400 font-medium">
                  {(t.total_bytes / 1024).toFixed(1)} KB
                </span>
              </div>
            ))}
            {topTalkers.length === 0 && (
              <div className="text-xs text-slate-500 py-4 text-center">No traffic volume recorded yet.</div>
            )}
          </div>
        </div>
      </div>

      {/* Filter Bar */}
      <div className="bg-[#12151C] border border-[#232936] rounded-md p-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5">
          <div className="relative">
            <Search className="w-3.5 h-3.5 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={ipFilter}
              onChange={(e) => setIpFilter(e.target.value)}
              placeholder="Filter by IP (e.g. 192.168.1.20)..."
              className="bg-[#0B0D11] border border-[#232936] rounded pl-8 pr-3 py-1.5 text-xs text-slate-200 w-64 focus:outline-none focus:border-blue-500"
            />
          </div>

          <div className="flex items-center gap-1.5">
            <Filter className="w-3.5 h-3.5 text-slate-500 mr-1" />
            {['', 'TCP', 'UDP', 'ICMP'].map((proto) => (
              <button
                key={proto || 'ALL'}
                onClick={() => setProtocolFilter(proto)}
                className={`px-2.5 py-1 rounded text-xs font-medium cursor-pointer transition-colors ${
                  protocolFilter === proto
                    ? 'bg-blue-600 text-white'
                    : 'bg-[#0B0D11] text-slate-400 hover:text-slate-200 border border-[#232936]'
                }`}
              >
                {proto || 'All'}
              </button>
            ))}
          </div>
        </div>

        <button
          onClick={fetchTrafficAndNodes}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded bg-[#171B24] hover:bg-[#1E2330] border border-[#232936] text-xs text-slate-200 cursor-pointer"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          Refresh Flows
        </button>
      </div>

      {/* Flow Table */}
      <div className="bg-[#12151C] border border-[#232936] rounded-md overflow-hidden">
        <div className="px-4 py-3 border-b border-[#232936] flex items-center justify-between">
          <h3 className="text-sm font-medium text-slate-100 flex items-center gap-2">
            <Radio className="w-4 h-4 text-blue-400" />
            Captured Flow Records (PostgreSQL / SQLite)
          </h3>
          <span className="text-xs font-mono text-slate-400">{flows.length} flows displayed</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#171B24] text-slate-400 uppercase tracking-wider border-b border-[#232936]">
              <tr>
                <th className="px-4 py-2.5">Timestamp</th>
                <th className="px-4 py-2.5">Protocol</th>
                <th className="px-4 py-2.5">Source IP:Port</th>
                <th className="px-4 py-2.5">Destination IP:Port</th>
                <th className="px-4 py-2.5">Packets</th>
                <th className="px-4 py-2.5">Bytes</th>
                <th className="px-4 py-2.5">TCP Flags</th>
                <th className="px-4 py-2.5">Rate</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#232936] font-mono">
              {flows.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-4 py-8 text-center text-slate-500 font-sans">
                    No flow records match the current filter.
                  </td>
                </tr>
              ) : (
                flows.map((f) => (
                  <tr key={f.id} className="hover:bg-[#171B24]/70">
                    <td className="px-4 py-2.5 text-slate-400">
                      {new Date(f.timestamp).toLocaleTimeString()}
                    </td>
                    <td className="px-4 py-2.5">
                      <span className={`px-2 py-0.5 rounded border text-[11px] ${protoBadgeClass(f.protocol)}`}>
                        {f.protocol}
                      </span>
                    </td>
                    <td className="px-4 py-2.5 text-slate-200">
                      {f.src_ip}
                      {f.src_port ? <span className="text-slate-500">:{f.src_port}</span> : ''}
                    </td>
                    <td className="px-4 py-2.5 text-slate-200">
                      {f.dst_ip}
                      {f.dst_port ? <span className="text-slate-500">:{f.dst_port}</span> : ''}
                    </td>
                    <td className="px-4 py-2.5 text-slate-300">{f.packet_count}</td>
                    <td className="px-4 py-2.5 text-slate-300">{f.byte_count} B</td>
                    <td className="px-4 py-2.5">
                      {f.tcp_flags ? (
                        <span className="px-1.5 py-0.5 rounded bg-[#0B0D11] border border-[#232936] text-amber-300 text-[10px]">
                          {f.tcp_flags}
                        </span>
                      ) : (
                        <span className="text-slate-600">-</span>
                      )}
                    </td>
                    <td className="px-4 py-2.5 text-slate-400">
                      {f.bytes_per_second ? `${Math.round(f.bytes_per_second)} B/s` : '-'}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
