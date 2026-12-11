// API types matching backend/app/schemas.py

export interface HealthResponse {
  status: string
  version: string
  model_loaded: boolean
  ood_loaded: boolean
}

export interface DatasetInfo {
  id: number
  filename: string
  uploaded_at: string
  n_rows: number | null
  n_features: number | null
  status: string
}

export interface DatasetUploadResponse {
  dataset_id: number
  filename: string
  n_rows: number
  n_columns: number
  message: string
}

export interface PredictionResult {
  attack_class: number
  attack_name: string
  confidence: number
  ood_score: number
  decision: string
  reason: string
  prediction_id?: number | null
}

export interface BatchPredictResponse {
  dataset_id: number
  filename: string
  n_rows: number
  decision_counts: Record<string, number>
  results: PredictionResult[]
  truncated: boolean
  message: string
}

export interface PredictionRecord {
  id: number
  dataset_id: number | null
  timestamp: string
  src_ip: string | null
  dst_ip: string | null
  proto: string | null
  attack_class: number | null
  attack_name: string | null
  confidence: number | null
  ood_score: number | null
  decision: string | null
  reason: string | null
}

export interface HistoryResponse {
  total: number
  page: number
  page_size: number
  pages: number
  items: PredictionRecord[]
}

export interface DashboardSummary {
  total_predictions: number
  total_datasets: number
  decision_counts: Record<string, number>
  attack_counts: Record<string, number>
}

export interface DistributionItem {
  name: string
  count: number
}

export interface TimelineItem {
  date: string
  count: number
}

export interface ModelInfo {
  model_type: string
  n_features: number
  classes: Record<string, string>
  thresholds: Record<string, number>
  trained_on: string
}

export interface MetricsResponse {
  classification: Record<string, unknown>
  ood: Record<string, unknown>
  decision: Record<string, unknown>
}
