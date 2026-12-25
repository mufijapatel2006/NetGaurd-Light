import axios from 'axios';

export const DEFAULT_API_BASE = '';

export const createApiClient = (baseUrl = DEFAULT_API_BASE, token = null) => {
  const cleanBase = (baseUrl || '').replace(/\/$/, '');
  const headers = { 'Content-Type': 'application/json' };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  return axios.create({
    baseURL: cleanBase ? `${cleanBase}/api` : '/api',
    headers,
    timeout: 10000,
  });
};

const api = createApiClient();

export const dashboardApi = {
  getOverview: () => api.get('/overview'),
  getSummary: () => api.get('/v1/dashboard/summary'),
};

export const trafficApi = {
  getFlows: (params = {}) => api.get('/traffic', { params }),
  getLogs: (params = {}) => api.get('/v1/traffic', { params }),
  getProtocolDistribution: () => api.get('/traffic/protocols'),
  getTopTalkers: (limit = 5) => api.get('/traffic/top-talkers', { params: { limit } }),
};

export const nodeApi = {
  getNodes: (params = {}) => api.get('/nodes', { params }),
};

export const qosApi = {
  getLatest: () => api.get('/qos/latest'),
  getTimeseries: (window = '1h', limit = 40) =>
    api.get('/metrics/timeseries', { params: { window, limit } }),
};

export const anomalyApi = {
  getAnomalies: (params = {}) => api.get('/anomalies', { params }),
  updateStatus: (anomalyId, status) => api.patch(`/anomalies/${anomalyId}/status`, { status }),
};

export const alertApi = {
  getAlerts: (params = {}) => api.get('/alerts', { params }),
  updateStatus: (alertId, status) => api.patch(`/alerts/${alertId}`, { status }),
};

export default api;
