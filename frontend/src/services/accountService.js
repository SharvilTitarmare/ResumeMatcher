import api from './api';

export const accountService = {
  changePassword: (data) => api.put('/account/password', data).then((r) => r.data),
  changeEmail: (data) => api.put('/account/email', data).then((r) => r.data),
  deleteAccount: (data) => api.delete('/account', { data }).then((r) => r.data),
};
