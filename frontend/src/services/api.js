import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('careerlens_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const authApi = {
  register: (data) => api.post('/api/auth/register', data),
  login: (data) => api.post('/api/auth/login', data),
  me: () => api.get('/api/auth/me'),
};

export const resumesApi = {
  upload: (file) => {
    const form = new FormData();
    form.append('file', file);
    return api.post('/api/resumes/upload', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
  list: (page = 1, pageSize = 10) => api.get('/api/resumes', { params: { page, page_size: pageSize } }),
  get: (id) => api.get(`/api/resumes/${id}`),
  remove: (id) => api.delete(`/api/resumes/${id}`),
};

export const jobsApi = {
  create: (data) => api.post('/api/jobs', data),
  list: (page = 1, pageSize = 10) => api.get('/api/jobs', { params: { page, page_size: pageSize } }),
  get: (id) => api.get(`/api/jobs/${id}`),
  remove: (id) => api.delete(`/api/jobs/${id}`),
};

export const analysesApi = {
  analyze: (data) => api.post('/api/analyze', data),
  analyzeBatch: (data) => api.post('/api/analyze/batch', data),
  list: (page = 1, pageSize = 10, search = '') =>
    api.get('/api/analyses', { params: { page, page_size: pageSize, search: search || undefined } }),
  get: (id) => api.get(`/api/analyses/${id}`),
  remove: (id) => api.delete(`/api/analyses/${id}`),
};

export const modelsApi = {
  status: () => api.get('/api/models'),
  metrics: () => api.get('/api/models/metrics'),
  classify: (text, modelName = 'champion') => api.post('/api/models/classify', { text, model_name: modelName }),
};
