import axios, { AxiosInstance, AxiosError, InternalAxiosRequestConfig } from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export const apiClient: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

apiClient.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const token = localStorage.getItem('ucies-auth')
      ? JSON.parse(localStorage.getItem('ucies-auth')!).state.token
      : null
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('ucies-auth')
      window.location.href = '/login'
    }
    if (error.response?.status === 503) {
      const haltData = error.response.data as any
      if (haltData?.halt_active) {
        window.location.href = '/halt'
      }
    }
    return Promise.reject(error)
  }
)

export const api = {
  health: () => apiClient.get('/health'),

  halt: {
    status: () => apiClient.get('/constitutional-halt'),
    lift: (reason: string, authority: string) =>
      apiClient.post('/constitutional-halt/lift', { reason, authority }),
  },

  domains: {
    list: () => apiClient.get('/domains'),
    get: (id: string) => apiClient.get(`/domains/${id}`),
    create: (data: any) => apiClient.post('/domains', data),
    update: (id: string, data: any) => apiClient.patch(`/domains/${id}`, data),
    health: (id: string) => apiClient.get(`/domains/${id}/health`),
  },

  evidence: {
    list: (params?: any) => apiClient.get('/evidence', { params }),
    get: (id: string) => apiClient.get(`/evidence/${id}`),
    append: (data: any) => apiClient.post('/evidence', data),
    verify: (id: string) => apiClient.post(`/evidence/${id}/verify`),
  },

  knowledge: {
    list: (params?: any) => apiClient.get('/knowledge', { params }),
    get: (id: string) => apiClient.get(`/knowledge/${id}`),
    create: (data: any) => apiClient.post('/knowledge', data),
    transition: (id: string, state: string, authority: string) =>
      apiClient.post(`/knowledge/${id}/transition`, { state, authority }),
  },

  assessments: {
    list: (params?: any) => apiClient.get('/assessments', { params }),
    get: (id: string) => apiClient.get(`/assessments/${id}`),
    trigger: (data: any) => apiClient.post('/assessments', data),
    gates: (id: string) => apiClient.get(`/assessments/${id}/gates`),
  },

  gates: {
    evaluate: (gateId: string, data: any) => apiClient.post(`/gates/${gateId}/evaluate`, data),
    list: () => apiClient.get('/gates'),
  },

  reports: {
    get: (id: string, format?: string) => apiClient.get(`/reports/${id}`, { params: { format } }),
    list: (params?: any) => apiClient.get('/reports', { params }),
  },

  retention: {
    status: (className: string) => apiClient.get(`/retention/${className}/status`),
    enforce: (className: string, dryRun: boolean) =>
      apiClient.post(`/retention/${className}/enforce`, { dry_run: dryRun }),
  },

  metrics: {
    gates: () => apiClient.get('/metrics/gates'),
    halt: () => apiClient.get('/metrics/halt'),
    retention: () => apiClient.get('/metrics/retention'),
  },
}

export default apiClient