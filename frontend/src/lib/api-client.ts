/**
 * Small typed fetch wrapper used by the whole app.
 *
 * - Sends cookies (HTTP-only session cookie) with every request.
 * - Adds a timeout and JSON headers.
 * - Turns backend error envelopes into `ApiError`.
 */
import { config } from "@/lib/config"
import type { ApiErrorBody } from "@/types/api"

export class ApiError extends Error {
  readonly status: number
  readonly code: string
  readonly details: unknown
  readonly requestId: string | null

  constructor(options: {
    message: string
    status: number
    code: string
    details?: unknown
    requestId?: string | null
  }) {
    super(options.message)
    this.name = "ApiError"
    this.status = options.status
    this.code = options.code
    this.details = options.details
    this.requestId = options.requestId ?? null
  }
}

export interface RequestOptions extends Omit<RequestInit, "body"> {
  body?: unknown
  timeoutMs?: number
}

function buildUrl(path: string): string {
  if (/^https?:\/\//i.test(path)) return path
  const normalised = path.startsWith("/") ? path : `/${path}`
  return `${config.apiBaseUrl}${normalised}`
}

function isApiErrorBody(value: unknown): value is ApiErrorBody {
  return (
    typeof value === "object" &&
    value !== null &&
    "error" in value &&
    typeof (value as ApiErrorBody).error?.message === "string"
  )
}

async function request<T>(method: string, path: string, options: RequestOptions = {}): Promise<T> {
  const { body, timeoutMs = config.requestTimeoutMs, headers, signal, ...rest } = options
  const controller = new AbortController()
  const timeout = setTimeout(() => controller.abort(), timeoutMs)
  signal?.addEventListener("abort", () => controller.abort(), { once: true })

  try {
    const response = await fetch(buildUrl(path), {
      ...rest,
      method,
      credentials: "include",
      signal: controller.signal,
      headers: {
        Accept: "application/json",
        ...(body !== undefined ? { "Content-Type": "application/json" } : {}),
        ...headers,
      },
      ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
    })

    const requestId = response.headers.get("X-Request-ID")
    const text = await response.text()
    const payload: unknown = text ? JSON.parse(text) : null

    if (!response.ok) {
      if (isApiErrorBody(payload)) {
        throw new ApiError({
          message: payload.error.message,
          code: payload.error.code,
          details: payload.error.details,
          status: response.status,
          requestId: payload.request_id ?? requestId,
        })
      }
      throw new ApiError({
        message: `Request failed with status ${response.status}.`,
        code: `http_${response.status}`,
        status: response.status,
        requestId,
      })
    }

    return payload as T
  } catch (error) {
    if (error instanceof ApiError) throw error
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new ApiError({
        message: "The server did not answer in time.",
        code: "timeout",
        status: 0,
      })
    }
    throw new ApiError({
      message: error instanceof Error ? error.message : "Network request failed.",
      code: "network_error",
      status: 0,
    })
  } finally {
    clearTimeout(timeout)
  }
}

export const apiClient = {
  get: <T>(path: string, options?: RequestOptions) => request<T>("GET", path, options),
  post: <T>(path: string, body?: unknown, options?: RequestOptions) =>
    request<T>("POST", path, { ...options, body }),
  patch: <T>(path: string, body?: unknown, options?: RequestOptions) =>
    request<T>("PATCH", path, { ...options, body }),
  put: <T>(path: string, body?: unknown, options?: RequestOptions) =>
    request<T>("PUT", path, { ...options, body }),
  delete: <T>(path: string, options?: RequestOptions) => request<T>("DELETE", path, options),
}
