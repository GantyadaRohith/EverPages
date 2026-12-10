import { render, screen, waitFor } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { createMemoryRouter, RouterProvider } from "react-router-dom"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import { BookPage } from "@/pages/book-page"
import { BookSuccessPage } from "@/pages/book-success-page"
import { BookWritePage } from "@/pages/book-write-page"

const slug = "summer-of-2026"

const info = {
  title: "Summer of 2026",
  owner_display_name: "Mira",
  introduction: "Words from my people.",
  cover_theme: "parchment",
  allow_anonymous: true,
  requires_password: false,
  show_entries_publicly: false,
  moderation_enabled: false,
  form_token: "signed-form-token",
}

function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  })
}

function renderAt(_element: React.ReactNode, path: string) {
  const router = createMemoryRouter(
    [
      { path: "/book/:slug", element: <BookPage /> },
      { path: "/book/:slug/write", element: <BookWritePage /> },
      { path: "/book/:slug/success", element: <BookSuccessPage /> },
      { path: "/", element: <p>Home</p> },
    ],
    { initialEntries: [path] },
  )
  return render(<RouterProvider router={router} />)
}

function mockApi(overrides: (url: string, init?: RequestInit) => Response | null = () => null) {
  const fetchMock = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input)
    const custom = overrides(url, init)
    if (custom) return Promise.resolve(custom)
    if (url.endsWith(`/public/diaries/${slug}`)) return Promise.resolve(jsonResponse(info))
    if (url.includes("/contributions") && init?.method === "POST") {
      return Promise.resolve(jsonResponse({ status: "received", pending_approval: false }, 201))
    }
    if (url.includes("/contributions")) {
      return Promise.resolve(
        jsonResponse({ data: [], meta: { page: 1, per_page: 20, total: 0, has_more: false } }),
      )
    }
    return Promise.resolve(jsonResponse({ message: "ok" }))
  })
  vi.stubGlobal("fetch", fetchMock)
  return fetchMock
}

beforeEach(() => {
  window.localStorage.clear()
})

afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe("BookPage", () => {
  it("welcomes a guest without asking for an account", async () => {
    mockApi()
    renderAt(<BookPage />, `/book/${slug}`)

    expect(await screen.findByRole("heading", { name: "Summer of 2026" })).toBeInTheDocument()
    expect(screen.getByText(/kept by mira/i)).toBeInTheDocument()
    expect(screen.getByRole("link", { name: /leave a memory/i })).toHaveAttribute(
      "href",
      `/book/${slug}/write`,
    )
    expect(screen.queryByText(/sign in/i)).not.toBeInTheDocument()
  })

  it("asks for the password and then opens the book", async () => {
    let calls = 0
    mockApi((url) => {
      if (url.endsWith(`/public/diaries/${slug}`)) {
        calls += 1
        if (calls === 1) {
          return jsonResponse(
            {
              success: false,
              error: {
                code: "password_required",
                message: "This diary needs a password.",
                details: { title: "Summer of 2026", requires_password: true },
              },
            },
            401,
          )
        }
      }
      if (url.endsWith("/unlock")) {
        return jsonResponse({ message: "The book is open." })
      }
      return null
    })

    renderAt(<BookPage />, `/book/${slug}`)

    expect(await screen.findByLabelText(/book password/i)).toBeInTheDocument()
    await userEvent.type(screen.getByLabelText(/book password/i), "a-long-book-password")
    await userEvent.click(screen.getByRole("button", { name: /open this book/i }))

    expect(await screen.findByRole("heading", { name: "Summer of 2026" })).toBeInTheDocument()
  })
})

describe("BookWritePage", () => {
  it("validates an empty entry before sending", async () => {
    const fetchMock = mockApi()
    renderAt(<BookWritePage />, `/book/${slug}/write`)

    await screen.findByRole("heading", { name: /a page for mira/i })
    await userEvent.click(screen.getByRole("button", { name: /send my words/i }))

    expect(await screen.findByRole("alert")).toHaveTextContent(/write a few words/i)
    const post = fetchMock.mock.calls.find(([, init]) => init?.method === "POST")
    expect(post).toBeUndefined()
  })

  it("inserts a writing prompt into the textarea", async () => {
    mockApi()
    renderAt(<BookWritePage />, `/book/${slug}/write`)

    await screen.findByRole("heading", { name: /a page for mira/i })
    await userEvent.click(screen.getByRole("button", { name: /the first thing i remember/i }))

    const box = await screen.findByLabelText(/your memory/i)
    expect((box as HTMLTextAreaElement).value).toMatch(
      /the first thing i remember about you/i,
    )
  })

  it("autosaves and restores a draft", async () => {
    mockApi()
    const first = renderAt(<BookWritePage />, `/book/${slug}/write`)
    const box = await screen.findByLabelText(/your memory/i)
    await userEvent.type(box, "A draft I do not want to lose.")

    await waitFor(() => {
      expect(window.localStorage.getItem(`everpages:draft:${slug}`)).toContain(
        "A draft I do not want to lose.",
      )
    })
    first.unmount()

    renderAt(<BookWritePage />, `/book/${slug}/write`)
    expect(await screen.findByText(/restored the draft/i)).toBeInTheDocument()
    expect(await screen.findByLabelText(/your memory/i)).toHaveValue(
      "A draft I do not want to lose.",
    )
  })

  it("shows a safe preview and keeps the honeypot hidden", async () => {
    mockApi()
    const { container } = renderAt(<BookWritePage />, `/book/${slug}/write`)

    const box = await screen.findByLabelText(/your memory/i)
    await userEvent.type(box, "You were **always** kind.")
    await userEvent.click(screen.getByRole("button", { name: /preview my words/i }))

    expect(
      await screen.findByRole("heading", { name: "Your words", level: 2 }),
    ).toBeInTheDocument()
    expect(screen.getByText("always").tagName).toBe("STRONG")

    const honeypot = container.querySelector('input[name="website"]')
    expect(honeypot).not.toBeNull()
    expect(honeypot?.closest("[hidden]")).not.toBeNull()
  })

  it("sends the entry and shows the success page", async () => {
    mockApi()
    renderAt(<BookWritePage />, `/book/${slug}/write`)

    await userEvent.type(
      await screen.findByRole("textbox", { name: /your name/i }),
      "Sam",
    )
    await userEvent.type(screen.getByLabelText(/your memory/i), "Thank you for the summers.")
    await userEvent.click(screen.getByRole("button", { name: /send my words/i }))

    expect(
      await screen.findByRole("heading", { name: /your words have found their place/i }),
    ).toBeInTheDocument()
    expect(window.localStorage.getItem(`everpages:draft:${slug}`)).toBeNull()
  })

  it("explains a 429 without losing the words", async () => {
    mockApi((url, init) => {
      if (url.includes("/contributions") && init?.method === "POST") {
        return jsonResponse(
          {
            success: false,
            error: { code: "rate_limited", message: "Too many requests." },
          },
          429,
        )
      }
      return null
    })
    renderAt(<BookWritePage />, `/book/${slug}/write`)

    await userEvent.type(await screen.findByLabelText(/your memory/i), "One more memory.")
    await userEvent.click(screen.getByRole("button", { name: /send my words/i }))

    expect(await screen.findByRole("alert")).toHaveTextContent(/too many entries/i)
    expect(screen.getByLabelText(/your memory/i)).toHaveValue("One more memory.")
  })
})

describe("BookSuccessPage", () => {
  it("shows the exact thank-you sentence", () => {
    renderAt(<BookSuccessPage />, `/book/${slug}/success`)
    expect(
      screen.getByRole("heading", {
        name: "Your words have found their place in this little book. Thank you for leaving a piece of yourself here.",
      }),
    ).toBeInTheDocument()
  })
})
