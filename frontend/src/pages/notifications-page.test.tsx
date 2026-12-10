import { render, screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { createMemoryRouter, RouterProvider } from "react-router-dom"
import { afterEach, describe, expect, it, vi } from "vitest"

import { NotificationsPage } from "@/pages/notifications-page"

const notes = [
  {
    id: "65f1c2a9b1a2c3d4e5f61001",
    type: "contribution",
    title: "New words in “Summer”",
    body: "A friend left a memory.",
    link: "/account/diaries/abc",
    read_at: null,
    created_at: "2026-12-10T07:00:00Z",
  },
  {
    id: "65f1c2a9b1a2c3d4e5f61002",
    type: "capsule",
    title: "A capsule opened",
    body: "Your capsule is ready to read.",
    link: "/capsules",
    read_at: null,
    created_at: "2026-12-09T07:00:00Z",
  },
]

function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  })
}

function mockApi() {
  const fetchMock = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input)
    if (url.endsWith("/notifications/read-all")) {
      return Promise.resolve(jsonResponse({ unread_count: 0 }))
    }
    if (url.includes("/notifications/") && init?.method === "DELETE") {
      return Promise.resolve(new Response(null, { status: 204 }))
    }
    if (url.includes("/notifications?")) {
      return Promise.resolve(
        jsonResponse({
          data: notes,
          meta: { page: 1, per_page: 50, total: 2, has_more: false },
          unread_count: 2,
        }),
      )
    }
    return Promise.resolve(jsonResponse({ message: "ok" }))
  })
  vi.stubGlobal("fetch", fetchMock)
  return fetchMock
}

function renderPage() {
  const router = createMemoryRouter(
    [
      { path: "/notifications", element: <NotificationsPage /> },
      { path: "/account", element: <p>Account page</p> },
    ],
    { initialEntries: ["/notifications"] },
  )
  return render(<RouterProvider router={router} />)
}

afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe("NotificationsPage", () => {
  it("lists notifications and marks them all read", async () => {
    mockApi()
    renderPage()

    expect(await screen.findByText("New words in “Summer”")).toBeInTheDocument()
    expect(screen.getByText("2 unread")).toBeInTheDocument()

    await userEvent.click(screen.getByRole("button", { name: /mark all read/i }))

    expect(await screen.findByText("All caught up.")).toBeInTheDocument()
    expect(screen.queryByText("New")).not.toBeInTheDocument()
  })

  it("deletes one notification", async () => {
    const fetchMock = mockApi()
    renderPage()

    await screen.findByText("A capsule opened")
    await userEvent.click(
      screen.getByRole("button", { name: /delete new words in/i }),
    )

    expect(await screen.findByText("A capsule opened")).toBeInTheDocument()
    expect(screen.queryByText("New words in “Summer”")).not.toBeInTheDocument()
    expect(
      fetchMock.mock.calls.some(
        ([input, init]) =>
          String(input).includes(notes[0].id) && init?.method === "DELETE",
      ),
    ).toBe(true)
  })
})
