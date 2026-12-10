import { render, screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { createMemoryRouter, RouterProvider } from "react-router-dom"
import { afterEach, describe, expect, it, vi } from "vitest"

import { AuthProvider } from "@/context/auth-context"
import { SharedDiaryPage } from "@/pages/shared-diary-page"

const friend = {
  id: "65f1c2a9b1a2c3d4e5f60001",
  email: "friend@example.com",
  username: "friend_writer",
  display_name: "Friend",
  avatar_url: null,
  bio: null,
  is_verified: false,
  created_at: "2026-12-10T07:00:00Z",
}

const diary = {
  id: "65f1c2a9b1a2c3d4e5f60002",
  owner_id: "65f1c2a9b1a2c3d4e5f60003",
  title: "Summer of 2026",
  slug: "summer-of-2026",
  description: "Words from my people.",
  cover_theme: "parchment",
  privacy: "public",
  status: "active",
  contribution_count: 1,
  created_at: "2026-12-01T10:00:00Z",
  updated_at: "2026-12-01T10:00:00Z",
}

const existingEntry = {
  id: "65f1c2a9b1a2c3d4e5f60004",
  diary_id: diary.id,
  author_id: "65f1c2a9b1a2c3d4e5f60005",
  author_name: "Sam",
  entry_type: "memory",
  title: null,
  content: "You always made the last day of term feel like the first.",
  status: "published",
  media_ids: [],
  created_at: "2026-12-02T10:00:00Z",
  updated_at: "2026-12-02T10:00:00Z",
}

function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  })
}

function mockApi() {
  const fetchMock = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input)
    if (url.endsWith("/auth/me")) return Promise.resolve(jsonResponse(friend))
    if (url.endsWith("/diaries/public/summer-of-2026")) {
      return Promise.resolve(jsonResponse(diary))
    }
    if (url.includes("/contributions")) {
      if (init?.method === "POST") {
        const body = JSON.parse(String(init.body)) as { content: string }
        return Promise.resolve(
          jsonResponse(
            {
              ...existingEntry,
              id: "65f1c2a9b1a2c3d4e5f60006",
              author_id: friend.id,
              author_name: "Friend",
              content: body.content,
            },
            201,
          ),
        )
      }
      return Promise.resolve(
        jsonResponse({
          data: [existingEntry],
          meta: { page: 1, per_page: 50, total: 1, has_more: false },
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
    [{ path: "/d/:slug", element: <SharedDiaryPage /> }],
    { initialEntries: ["/d/summer-of-2026"] },
  )
  return render(
    <AuthProvider>
      <RouterProvider router={router} />
    </AuthProvider>,
  )
}

afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe("SharedDiaryPage", () => {
  it("shows the diary and its entries", async () => {
    mockApi()
    renderPage()

    expect(await screen.findByRole("heading", { name: "Summer of 2026" })).toBeInTheDocument()
    expect(await screen.findByText("Sam")).toBeInTheDocument()
    expect(screen.getByText(/you always made the last day/i)).toBeInTheDocument()
    expect(screen.getByRole("heading", { name: /leave a few words/i })).toBeInTheDocument()
  })

  it("adds a new entry from the form", async () => {
    mockApi()
    renderPage()

    const box = await screen.findByLabelText(/your words/i)
    await userEvent.type(box, "Thank you for the summers.")
    await userEvent.click(screen.getByRole("button", { name: /add entry/i }))

    expect(await screen.findByText("Thank you for the summers.")).toBeInTheDocument()
    expect(screen.getByText("Friend")).toBeInTheDocument()
  })

  it("asks anonymous visitors to sign in", async () => {
    const fetchMock = vi.fn(() =>
      Promise.resolve(
        jsonResponse(
          { success: false, error: { code: "authentication_error", message: "No session." } },
          401,
        ),
      ),
    )
    vi.stubGlobal("fetch", fetchMock)
    renderPage()

    expect(
      await screen.findByRole("heading", { name: /this page is shared with friends/i }),
    ).toBeInTheDocument()
  })
})
