import { useCallback, useEffect, useState } from "react"

import { fetchApplicationHealth, fetchDatabaseHealth } from "@/services/health"
import type { DatabaseHealthResponse, HealthResponse } from "@/types/api"

export type HealthState =
  | { phase: "loading" }
  | { phase: "ready"; api: HealthResponse; database: DatabaseHealthResponse | null }
  | { phase: "error"; message: string }

/**
 * Load API and database health. The database result is `null` when the
 * request fails, and the failure message is kept for display.
 */
export function useHealth() {
  const [state, setState] = useState<HealthState>({ phase: "loading" })
  const [databaseError, setDatabaseError] = useState<string | null>(null)

  const load = useCallback(async () => {
    setState({ phase: "loading" })
    setDatabaseError(null)
    try {
      const api = await fetchApplicationHealth()
      let database: DatabaseHealthResponse | null = null
      try {
        database = await fetchDatabaseHealth()
      } catch (error) {
        setDatabaseError(
          error instanceof Error ? error.message : "Database check failed.",
        )
      }
      setState({ phase: "ready", api, database })
    } catch (error) {
      setState({
        phase: "error",
        message: error instanceof Error ? error.message : "Could not reach the server.",
      })
    }
  }, [])

  useEffect(() => {
    void load()
  }, [load])

  return { state, databaseError, retry: load }
}
