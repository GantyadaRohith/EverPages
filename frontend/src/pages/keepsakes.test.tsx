import { render, screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { createMemoryRouter, RouterProvider } from "react-router-dom"
import { afterEach, describe, expect, it, vi } from "vitest"

import { CapsulesPage } from "@/pages/capsules-page"
import { LettersPage } from "@/pages/letters-page"

const diary = {
  id: "65f1c2a9b1a2c3d4e5f60010",
  owner_id: "65f1c2a9b1a2c3d4e5f60001",
  title: "Summer of 2026",
  slug: "summer-of-2026",
  description: null,
  cover_theme: "parchment",
  privacy: "private",
  status: "active",
  contribution_count: 0,
  created_at: "2026-12-01T10:00:00Z",
  updated_at: "2026-12-01T10:00:00Z",
}

const sealedCapsule = {
  id: "65f1c2a9b1a2c3d4e5f60011",
  diary_id: diary.id,
  title: "Open when you miss home",
  unlock_at: "2027-06-01T10:00:00Z",
  is_locked: true,
  content: null,
  created_at: "2026-12-01T10:00:00Z",
}

const scheduledLetter = {
  id: "65f1c2a9b1a2c3d4e5f60012",
  diary_id: null,
  recipient_email: "friend@example.com",
  subject: "When the winter comes",
  body: "I hope you are warm and well.",
  deliver_at: "2027-01-01T10:00:00Z",
  status: "scheduled",
  created_at: "2026-12-01T10:00:00Z",
}

function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  })
}

function renderAt(element: React.ReactNode, path: string) {
  const router = createMemoryRouter([{ path, element }], {
    initialEntries: [path],
  })
  return render(<RouterProvider router={router} />)
}

function mockApi(handlers: (url: string, init?: RequestInit) => Response | null) {
  const fetchMock = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
    const handled = handlers(String(input), init)
    return Promise.resolve(handled ?? jsonResponse({ message: "ok" }))
  })
  vi.stubGlobal("fetch", fetchMock)
  return fetchMock
}

afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe("CapsulesPage", () => {
  it("keeps a sealed capsule closed", async () => {
    mockApi((url) => {
      if (url.includes("/capsules")) {
        return jsonResponse({
          data: [sealedCapsule],
          meta: { page: 1, per_page: 20, total: 1, has_more: false },
        })
      }
      if (url.includes("/diaries")) {
        return jsonResponse({
          data: [diary],
          meta: { page: 1, per_page: 50, total: 1, has_more: false },
        })
      }
      return null
    })

    renderAt(<CapsulesPage />, "/capsules")

    expect(await screen.findByText("Open when you miss home")).toBeInTheDocument()
    expect(screen.getByText("Sealed")).toBeInTheDocument()
    expect(screen.queryByText(/kitchen always smelled/i)).not.toBeInTheDocument()

    const button = screen.getByRole("button", { name: /still sealed/i })
    expect(button).toBeDisabled()
  })

  it("seals a new capsule", async () => {
    const fetchMock = mockApi((url, init) => {
      if (url.endsWith("/capsules") && init?.method === "POST") {
        return jsonResponse(
          { ...sealedCapsule, id: "65f1c2a9b1a2c3d4e5f60013", title: "For later" },
          201,
        )
      }
      if (url.includes("/capsules")) {
        return jsonResponse({
          data: [],
          meta: { page: 1, per_page: 20, total: 0, has_more: false },
        })
      }
      if (url.includes("/diaries")) {
        return jsonResponse({
          data: [diary],
          meta: { page: 1, per_page: 50, total: 1, has_more: false },
        })
      }
      return null
    })

    renderAt(<CapsulesPage />, "/capsules")

    await userEvent.type(await screen.findByLabelText(/title/i), "For later")
    await userEvent.type(screen.getByLabelText(/sealed words/i), "A quiet promise.")
    await userEvent.type(screen.getByLabelText(/open on/i), "2027-01-01T10:00")
    await userEvent.click(screen.getByRole("button", { name: /seal capsule/i }))

    expect(await screen.findByText("For later")).toBeInTheDocument()
    expect(fetchMock).toHaveBeenCalled()
  })
})

describe("LettersPage", () => {
  it("lists a scheduled letter and can cancel it", async () => {
    mockApi((url, init) => {
      if (url.endsWith("/cancel")) {
        return jsonResponse({ ...scheduledLetter, status: "cancelled" })
      }
      if (url.includes("/letters")) {
        return jsonResponse({
          data: [scheduledLetter],
          meta: { page: 1, per_page: 20, total: 1, has_more: false },
        })
      }
      if (url.includes("/diaries")) {
        return jsonResponse({
          data: [diary],
          meta: { page: 1, per_page: 50, total: 1, has_more: false },
        })
      }
      return init?.method === "POST" ? jsonResponse({}, 201) : null
    })

    renderAt(<LettersPage />, "/letters")

    expect(await screen.findByText("When the winter comes")).toBeInTheDocument()
    await userEvent.click(screen.getByRole("button", { name: /cancel letter/i }))

    expect(await screen.findByText("cancelled")).toBeInTheDocument()
  })

  it("schedules a new letter", async () => {
    mockApi((url, init) => {
      if (url.includes("/letters") && init?.method === "POST") {
        const body = JSON.parse(String(init.body)) as Record<string, string>
        return jsonResponse(
          {
            ...scheduledLetter,
            id: "65f1c2a9b1a2c3d4e5f60014",
            subject: body.subject,
            deliver_at: body.deliver_at,
          },
          201,
        )
      }
      if (url.includes("/letters")) {
        return jsonResponse({
          data: [],
          meta: { page: 1, per_page: 20, total: 0, has_more: false },
        })
      }
      if (url.includes("/diaries")) {
        return jsonResponse({
          data: [],
          meta: { page: 1, per_page: 50, total: 0, has_more: false },
        })
      }
      return null
    })

    renderAt(<LettersPage />, "/letters")

    await userEvent.type(await screen.findByLabelText(/recipient email/i), "friend@example.com")
    await userEvent.type(screen.getByLabelText(/subject/i), "A later hello")
    await userEvent.type(screen.getByLabelText("Your letter", { exact: true }), "I hope you are well.")
    await userEvent.type(screen.getByLabelText(/deliver on/i), "2027-03-01T09:00")
    await userEvent.click(screen.getByRole("button", { name: /schedule letter/i }))

    expect(await screen.findByText("A later hello")).toBeInTheDocument()
  })
})
