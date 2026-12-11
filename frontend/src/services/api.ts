import axios from 'axios'
import type {
  BatchPredictResponse,
  DashboardSummary,
  DatasetInfo,
  DatasetUploadResponse,
  DistributionItem,
  HealthResponse,
  HistoryResponse,
  MetricsResponse,
  ModelInfo,
  PredictionResult,
  TimelineItem,
} from '../types'

const api = axios.create({ baseURL: '/api', timeout: 120000 })

export const apiService = {
  health: () => api.get<HealthResponse>('/health').then((r) => r.data),

  uploadDataset: (file: File) => {
    const form = new FormData()
    form.append('file', file)
    return api
      .post<DatasetUploadResponse>('/dataset/upload', form)
      .then((r) => r.data)
  },

  datasetInfo: () =>
    api.get<{ datasets: DatasetInfo[] }>('/dataset/info').then((r) => r.data),

  predict: (features: Record<string, unknown>) =>
    api
      .post<PredictionResult>('/predict', { features })
      .then((r) => r.data),

  predictBatch: (file: File) => {
    const form = new FormData()
    form.append('file', file)
    return api
      .post<BatchPredictResponse>('/predict/batch', form)
      .then((r) => r.data)
  },

  dashboardSummary: () =>
    api.get<DashboardSummary>('/dashboard/summary').then((r) => r.data),

  attackDistribution: () =>
    api
      .get<DistributionItem[]>('/dashboard/attack-distribution')
      .then((r) => r.data),

  deviceDistribution: () =>
    api
      .get<DistributionItem[]>('/dashboard/device-distribution')
      .then((r) => r.data),

  decisionDistribution: () =>
    api
      .get<DistributionItem[]>('/dashboard/decision-distribution')
      .then((r) => r.data),

  timeline: (days = 30) =>
    api
      .get<TimelineItem[]>('/dashboard/timeline', { params: { days } })
      .then((r) => r.data),

  history: (params: {
    page?: number
    page_size?: number
    decision?: string
    attack_name?: string
    date_from?: string
    date_to?: string
  }) =>
    api.get<HistoryResponse>('/history', { params }).then((r) => r.data),

  modelInfo: () => api.get<ModelInfo>('/model/info').then((r) => r.data),

  modelMetrics: () =>
    api.get<MetricsResponse>('/model/metrics').then((r) => r.data),
}
