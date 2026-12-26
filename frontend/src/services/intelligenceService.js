import api from './api';

export const intelligenceService = {
  status: () => api.get('/intelligence/status').then((r) => r.data),
  modelMetrics: () => api.get('/intelligence/model-metrics').then((r) => r.data),
  classify: (payload) => api.post('/intelligence/classify', payload).then((r) => r.data),
  analyzeResume: (resumeId) => api.post(`/intelligence/analyze-resume/${resumeId}`).then((r) => r.data),
  listAnalyses: () => api.get('/analyses').then((r) => r.data),
  getAnalysis: (id) => api.get(`/analyses/${id}`).then((r) => r.data),
  deleteAnalysis: (id) => api.delete(`/analyses/${id}`).then((r) => r.data),
  searchSkills: (params = {}) => api.get('/intelligence/esco/skills', { params }).then((r) => r.data),
  searchOccupations: (params = {}) => api.get('/intelligence/esco/occupations', { params }).then((r) => r.data),
  occupationDetail: (occId) => api.get(`/intelligence/esco/occupations/${encodeURIComponent(occId)}`).then((r) => r.data),
  categories: () => api.get('/intelligence/esco/categories').then((r) => r.data),
};
