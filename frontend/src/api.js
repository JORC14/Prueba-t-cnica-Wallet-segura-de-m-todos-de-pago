const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

async function request(path, { token, ...options } = {}) {
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    headers,
  });

  let data = null;
  const text = await response.text();
  if (text) {
    data = JSON.parse(text);
  }

  if (!response.ok) {
    throw new ApiError(data?.detail || data?.message || 'No se pudo completar la operacion', response.status);
  }

  return data;
}

export const api = {
  register: (payload) => request('/api/auth/register', { method: 'POST', body: JSON.stringify(payload) }),
  login: (payload) => request('/api/auth/login', { method: 'POST', body: JSON.stringify(payload) }),
  logout: (token) => request('/api/auth/logout', { method: 'POST', token }),
  profile: (token) => request('/api/users/me', { token }),
  listPaymentMethods: (token, filters = {}, pagination = {}) => {
    const params = new URLSearchParams();
    if (filters.status) params.set('status', filters.status);
    if (filters.methodType) params.set('method_type', filters.methodType);
    params.set('skip', String(pagination.skip ?? 0));
    params.set('limit', String(pagination.limit ?? 10));
    return request(`/api/payment-methods?${params.toString()}`, { token });
  },
  listAuditLogs: (token) => request('/api/audit-logs/me?limit=8', { token }),
  securitySummary: (token) => request('/api/security/me', { token }),
  detectCard: (token, identifier) =>
    request('/api/payment-methods/detect-card', { method: 'POST', token, body: JSON.stringify({ identifier }) }),
  createPaymentMethod: (token, payload) =>
    request('/api/payment-methods', { method: 'POST', token, body: JSON.stringify(payload) }),
  getPaymentMethod: (token, id) => request(`/api/payment-methods/${id}`, { token }),
  deactivatePaymentMethod: (token, id) =>
    request(`/api/payment-methods/${id}`, { method: 'DELETE', token }),
};
