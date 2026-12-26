import api from './api';

export const profileService = {
  get: () => api.get('/profile').then((r) => r.data),
  update: (data) => api.put('/profile', data).then((r) => r.data),
  onboarding: (data) => api.post('/profile/onboarding', data).then((r) => r.data),
  updatePreferences: (data) => api.put('/profile/preferences', data).then((r) => r.data),
  uploadAvatar: (file) => {
    const fd = new FormData();
    fd.append('file', file);
    return api.post('/profile/avatar', fd, { headers: { 'Content-Type': 'multipart/form-data' } }).then((r) => r.data);
  },
  getAvatarBlobUrl: async (filename) => {
    if (!filename) return null;
    const res = await api.get(`/profile/avatar/${encodeURIComponent(filename)}`, { responseType: 'blob' });
    return window.URL.createObjectURL(res.data);
  },
  activity: () => api.get('/profile/activity').then((r) => r.data),
  exportData: () => api.get('/profile/export-data').then((r) => r.data),
};
