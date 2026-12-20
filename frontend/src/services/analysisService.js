import api from './api';

export const analysisService = {
  analyze: (data) => api.post('/analysis/analyze', data).then((r) => r.data),
  list: () => api.get('/analysis/').then((r) => r.data),
  get: (id) => api.get(`/analysis/${id}`).then((r) => r.data),
  remove: (id) => api.delete(`/analysis/${id}`).then((r) => r.data),
  downloadPdf: async (id) => {
    const response = await api.get(`/reports/${id}/pdf`, { responseType: 'blob' });
    const url = window.URL.createObjectURL(new Blob([response.data], { type: 'application/pdf' }));
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', `SkillMatch_Report_${id}.pdf`);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  },
};
