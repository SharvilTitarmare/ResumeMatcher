import api from './api';

export const resumeService = {
  upload: (file, onUploadProgress) => {
    const formData = new FormData();
    formData.append('file', file);
    return api
      .post('/resume/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        onUploadProgress,
      })
      .then((r) => r.data);
  },
  list: () => api.get('/resume/').then((r) => r.data),
  get: (id) => api.get(`/resume/${id}`).then((r) => r.data),
  remove: (id) => api.delete(`/resume/${id}`).then((r) => r.data),
  reprocess: (id) => api.post(`/resume/${id}/reprocess`).then((r) => r.data),
};
