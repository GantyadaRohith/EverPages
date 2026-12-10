/** Runtime configuration read from Vite environment variables. */

const DEFAULT_API_BASE_URL = "http://127.0.0.1:8000/api/v1"

export const config = {
  appName: import.meta.env.VITE_APP_NAME ?? "EverPages",
  apiBaseUrl: (import.meta.env.VITE_API_BASE_URL ?? DEFAULT_API_BASE_URL).replace(/\/+$/, ""),
  requestTimeoutMs: 10_000,
} as const
