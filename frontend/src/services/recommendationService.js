import api from './api';

export const recommendationService = {
  list: (params = {}) => api.get('/recommendations/', { params }).then((r) => r.data),
  roadmap: (params = {}) => api.get('/recommendations/roadmap', { params }).then((r) => r.data),
  bySkill: (skillName) => api.get(`/recommendations/${encodeURIComponent(skillName)}`).then((r) => r.data),
  generate: (payload) => api.post('/recommendations/generate', payload).then((r) => r.data),
  updateProgress: (recommendationId, payload) =>
    api.post(`/recommendations/${recommendationId}/progress`, payload).then((r) => r.data),
};
