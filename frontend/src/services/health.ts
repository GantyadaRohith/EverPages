import { apiClient } from "@/lib/api-client"
import type { DatabaseHealthResponse, HealthResponse } from "@/types/api"

/** Liveness of the API process. */
export function fetchApplicationHealth() {
  return apiClient.get<HealthResponse>("/health")
}

/** MongoDB readiness. Returns 503 as an ApiError when the database is down. */
export function fetchDatabaseHealth() {
  return apiClient.get<DatabaseHealthResponse>("/health/database")
}
