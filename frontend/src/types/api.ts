/** Wire types that mirror the FastAPI response models. */

export interface HealthResponse {
  status: "ok" | "degraded" | "error"
  service: string
  version: string
  environment: string
  timestamp: string
}

export interface DatabaseHealthResponse {
  status: "ok" | "degraded" | "error"
  database: string
  connected: boolean
  latency_ms: number | null
  error: string | null
  timestamp: string
}

export interface ApiErrorBody {
  success: false
  error: {
    code: string
    message: string
    details?: unknown
  }
  request_id?: string | null
}
