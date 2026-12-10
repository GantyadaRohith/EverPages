import { render, screen } from "@testing-library/react"
import { createMemoryRouter, RouterProvider } from "react-router-dom"
import { beforeEach, describe, expect, it, vi } from "vitest"

import { ConnectivityPage } from "@/pages/connectivity-page"

const readyHealth = {
  status: "ok",
  service: "EverPages API",
  version: "0.1.0",
  environment: "test",
  timestamp: new Date().toISOString(),
}

const readyDatabase = {
  status: "ok",
  database: "everpages",
  connected: true,
  latency_ms: 3.2,
  error: null,
  timestamp: new Date().toISOString(),
}

function renderPage() {
  const router = createMemoryRouter([{ path: "/", element: <ConnectivityPage /> }])
  return render(<RouterProvider router={router} />)
}

beforeEach(() => {
  vi.restoreAllMocks()
})

describe("ConnectivityPage", () => {
  it("shows the live API and database state", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn((input: RequestInfo | URL) => {
        const url = String(input)
        const body = url.endsWith("/health/database") ? readyDatabase : readyHealth
        return Promise.resolve(
          new Response(JSON.stringify(body), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          }),
        )
      }),
    )

    renderPage()

    expect(await screen.findByText("0.1.0")).toBeInTheDocument()
    expect(await screen.findByText("Connected")).toBeInTheDocument()
    expect(screen.getByText("3.2 ms")).toBeInTheDocument()
  })

  it("explains a database outage without pretending it works", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn((input: RequestInfo | URL) => {
        const url = String(input)
        if (url.endsWith("/health/database")) {
          return Promise.resolve(
            new Response(
              JSON.stringify({
                success: false,
                error: { code: "service_unavailable", message: "Database is down." },
              }),
              { status: 503, headers: { "Content-Type": "application/json" } },
            ),
          )
        }
        return Promise.resolve(
          new Response(JSON.stringify(readyHealth), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          }),
        )
      }),
    )

    renderPage()

    expect(await screen.findByText("Unavailable")).toBeInTheDocument()
    expect(await screen.findByText(/MONGODB_URI/)).toBeInTheDocument()
  })
})
