import { afterEach, describe, expect, it, vi } from "vitest"

import { ApiError, apiClient } from "@/lib/api-client"
import { config } from "@/lib/config"

function mockFetchOnce(init: Response | Error) {
  const fetchMock = vi.fn()
  if (init instanceof Error) {
    fetchMock.mockRejectedValueOnce(init)
  } else {
    fetchMock.mockResolvedValueOnce(init)
  }
  vi.stubGlobal("fetch", fetchMock)
  return fetchMock
}

async function expectApiError(promise: Promise<unknown>): Promise<ApiError> {
  try {
    await promise
    throw new Error("Expected the request to fail.")
  } catch (error) {
    if (error instanceof ApiError) return error
    throw error
  }
}

afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe("apiClient", () => {
  it("joins the base URL and sends cookies", async () => {
    const fetchMock = mockFetchOnce(
      new Response(JSON.stringify({ status: "ok" }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    )

    const result = await apiClient.get<{ status: string }>("/health")

    expect(result.status).toBe("ok")
    const [url, init] = fetchMock.mock.calls[0]
    expect(url).toBe(`${config.apiBaseUrl}/health`)
    expect(init.credentials).toBe("include")
    expect(init.method).toBe("GET")
  })

  it("raises ApiError with the backend error envelope", async () => {
    mockFetchOnce(
      new Response(
        JSON.stringify({
          success: false,
          error: { code: "service_unavailable", message: "Database is down." },
          request_id: "req-1",
        }),
        { status: 503, headers: { "Content-Type": "application/json" } },
      ),
    )

    const error = await expectApiError(apiClient.get("/health/database"))

    expect(error.status).toBe(503)
    expect(error.code).toBe("service_unavailable")
    expect(error.message).toBe("Database is down.")
    expect(error.requestId).toBe("req-1")
  })

  it("wraps network failures", async () => {
    mockFetchOnce(new TypeError("Failed to fetch"))

    const error = await expectApiError(apiClient.get("/health"))

    expect(error.code).toBe("network_error")
    expect(error.status).toBe(0)
  })

  it("serialises JSON bodies on POST", async () => {
    const fetchMock = mockFetchOnce(
      new Response(JSON.stringify({ success: true }), {
        status: 201,
        headers: { "Content-Type": "application/json" },
      }),
    )

    await apiClient.post("/diaries", { title: "Summer" })

    const [, init] = fetchMock.mock.calls[0]
    expect(init.body).toBe(JSON.stringify({ title: "Summer" }))
    expect(init.headers["Content-Type"]).toBe("application/json")
  })
})
