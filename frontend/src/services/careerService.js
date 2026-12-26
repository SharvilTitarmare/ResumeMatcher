import api from './api';

export const careerService = {
  recommendations: (topK = 10) => api.get('/career/recommendations', { params: { top_k: topK } }).then((r) => r.data),
  occupations: (params = {}) => api.get('/career/occupations', { params }).then((r) => r.data),
  listSaved: () => api.get('/career/saved').then((r) => r.data),
  save: (payload) => api.post('/career/saved', payload).then((r) => r.data),
  removeSaved: (id) => api.delete(`/career/saved/${id}`).then((r) => r.data),
};
