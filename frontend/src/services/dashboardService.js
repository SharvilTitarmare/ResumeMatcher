import api from './api';

export const dashboardService = {
  overview: () => api.get('/dashboard/overview').then((r) => r.data),
  analytics: () => api.get('/dashboard/analytics').then((r) => r.data),
  recentActivity: () => api.get('/dashboard/recent-activity').then((r) => r.data),
};
