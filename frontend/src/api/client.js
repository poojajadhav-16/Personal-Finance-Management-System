const API_BASE = import.meta.env.VITE_API_BASE || '';

async function request(path, options = {}) {
  const token = localStorage.getItem('pfms_token');
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (res.status === 401) {
    localStorage.removeItem('pfms_token');
    localStorage.removeItem('pfms_user');
  }

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || `Request failed (${res.status})`);
  }
  return data;
}

export const api = {
  demoLogin: () => request('/api/auth/demo', { method: 'POST' }),
  login: (payload) => request('/api/auth/login', { method: 'POST', body: JSON.stringify(payload) }),
  register: (payload) => request('/api/auth/register', { method: 'POST', body: JSON.stringify(payload) }),
  getCategories: () => request('/api/categories'),
  getDashboardSummary: (monthYear) =>
    request(`/api/dashboard/summary${monthYear ? `?month_year=${encodeURIComponent(monthYear)}` : ''}`),
  getTransactions: (params = {}) => {
    const qs = new URLSearchParams();
    if (params.search) qs.set('search', params.search);
    if (params.category_id) qs.set('category_id', String(params.category_id));
    if (params.txn_type) qs.set('txn_type', params.txn_type);
    if (params.month_year) qs.set('month_year', params.month_year);
    const query = qs.toString();
    return request(`/api/transactions${query ? `?${query}` : ''}`);
  },
  predictCategory: (description) =>
    request('/api/transactions/predict-category', {
      method: 'POST',
      body: JSON.stringify({ description }),
    }),
  createTransaction: (payload) =>
    request('/api/transactions', { method: 'POST', body: JSON.stringify(payload) }),
  deleteTransaction: (id) => request(`/api/transactions/${id}`, { method: 'DELETE' }),
  getForecast: () => request('/api/analytics/forecast'),
  getGoals: () => request('/api/goals'),
  createGoal: (payload) => request('/api/goals', { method: 'POST', body: JSON.stringify(payload) }),
  deleteGoal: (id) => request(`/api/goals/${id}`, { method: 'DELETE' }),
  simulateGoal: (payload) =>
    request('/api/goals/simulate', { method: 'POST', body: JSON.stringify(payload) }),
};
