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
  download: async (id, filename = 'resume') => {
    const response = await api.get(`/resume/${id}/download`, { responseType: 'blob' });
    const url = window.URL.createObjectURL(new Blob([response.data]));
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', filename);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  },
};
