import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api';
const TOKEN_KEY = 'skillmatch_token';

const api = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true, // Send HttpOnly session cookie automatically
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      const path = window.location.pathname;
      const isPublic = ['/login', '/register', '/forgot-password', '/reset-password', '/'].includes(path);
      if (!isPublic) {
        localStorage.removeItem(TOKEN_KEY);
        window.dispatchEvent(new Event('skillmatch:unauthorized'));
      }
    }
    return Promise.reject(error);
  }
);

export const extractErrorMessage = (err, fallback = 'Something went wrong. Please try again.') => {
  const detail = err?.response?.data?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail) && detail.length > 0) {
    return detail.map((d) => d.msg || d.message || JSON.stringify(d)).join(' ');
  }
  return err?.message || fallback;
};

export { API_BASE_URL, TOKEN_KEY };
export default api;
