// Shared API client — matches backend contracts exactly.
import axios from 'axios';

export const TOKEN_KEY = 'praesto_token';
export const USER_KEY = 'praesto_user';
const api = axios.create({ baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000' });

api.interceptors.request.use((c) => {
  const t = localStorage.getItem(TOKEN_KEY);
  if (t) c.headers.Authorization = `Bearer ${t}`;
  return c;
});

api.interceptors.response.use(
  (r) => r,
  (e) => {
    if (e.response?.status === 401) {
      const p = location.pathname;
      const clear = () => {
        localStorage.removeItem(TOKEN_KEY);
        localStorage.removeItem(USER_KEY);
      };
      if (p.startsWith('/citizen') && !p.startsWith('/citizen/auth')) {
        clear();
        location.href = '/citizen/auth';
      } else if (p.startsWith('/volunteer') && !p.startsWith('/volunteer/auth')) {
        clear();
        location.href = '/volunteer/auth';
      } else if (
        !p.startsWith('/login') &&
        !p.startsWith('/citizen') &&
        !p.startsWith('/volunteer') &&
        p !== '/'
      ) {
        clear();
        location.href = '/login';
      }
    }
    return Promise.reject(e);
  },
);

export const errMsg = (e) => {
  const d = e.response?.data?.detail;
  if (typeof d === 'string') return d;
  if (Array.isArray(d)) return d.map((x) => x.msg).join(', ');
  return e.message || 'Something went wrong.';
};

// Backend may return an array or wrap it in an object; accept both.
export const asList = (d) =>
  Array.isArray(d) ? d : d?.items || d?.results || d?.requests || d?.resources || d?.suggestions || d?.data || [];

export const PRIORITIES = ['P1', 'P2', 'P3', 'P4', 'Unknown'];
export const priorityOf = (v) => {
  const m = String(v ?? '').toUpperCase().match(/P[1-4]/);
  return m ? m[0] : 'Unknown';
};
export const PRIORITY_LABEL = { P1: 'Critical', P2: 'High', P3: 'Moderate', P4: 'Low', Unknown: 'Needs review' };

// Backend POST /api/auth/token expects { email } (no password).
export const login = async (email) => (await api.post('/api/auth/token', { email: String(email).trim() })).data;

export const registerUser = async (payload) => (await api.post('/api/auth/register', payload)).data;

export default api;
