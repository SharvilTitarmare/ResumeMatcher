import api from './api';

export const chatService = {
  status: () => api.get('/chat/status').then((r) => r.data),
  send: (message) => api.post('/chat/message', { message }).then((r) => r.data),
  history: () => api.get('/chat/history').then((r) => r.data),
  clear: () => api.delete('/chat/history').then((r) => r.data),
};
