import { render, screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { createMemoryRouter, RouterProvider } from "react-router-dom"
import { afterEach, describe, expect, it, vi } from "vitest"

import { ProtectedRoute } from "@/components/auth/protected-route"
import { AuthProvider } from "@/context/auth-context"
import { AccountPage } from "@/pages/account-page"
import { LoginPage } from "@/pages/login-page"

const user = {
  id: "65f1c2a9b1a2c3d4e5f60718",
  email: "mira@example.com",
  username: "mira_writes",
  display_name: "Mira",
  avatar_url: null,
  bio: null,
  is_verified: false,
  created_at: "2026-12-10T07:00:00Z",
}

function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  })
}

function mockApi(options: { meStatus?: number; loginStatus?: number } = {}) {
  const fetchMock = vi.fn((input: RequestInfo | URL) => {
    const url = String(input)
    if (url.endsWith("/auth/me")) {
      return Promise.resolve(
        options.meStatus === 200
          ? jsonResponse(user)
          : jsonResponse(
              { success: false, error: { code: "authentication_error", message: "No session." } },
              401,
            ),
      )
    }
    if (url.endsWith("/auth/login")) {
      if (options.loginStatus && options.loginStatus !== 200) {
        return Promise.resolve(
          jsonResponse(
            {
              success: false,
              error: { code: "authentication_error", message: "Email or password is incorrect." },
            },
            options.loginStatus,
          ),
        )
      }
      return Promise.resolve(
        jsonResponse({ user, session_expires_at: "2026-12-17T07:00:00Z" }),
      )
    }
    if (url.includes("/diaries")) {
      return Promise.resolve(
        jsonResponse({
          data: [],
          meta: { page: 1, per_page: 20, total: 0, has_more: false },
        }),
      )
    }
    return Promise.resolve(jsonResponse({ message: "ok" }))
  })
  vi.stubGlobal("fetch", fetchMock)
  return fetchMock
}

function renderApp(initialPath: string) {
  const router = createMemoryRouter(
    [
      { path: "/login", element: <LoginPage /> },
      {
        path: "/account",
        element: (
          <ProtectedRoute>
            <AccountPage />
          </ProtectedRoute>
        ),
      },
    ],
    { initialEntries: [initialPath] },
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

describe("authentication screens", () => {
  it("sends an anonymous visitor from /account to the sign-in page", async () => {
    mockApi({ meStatus: 401 })
    renderApp("/account")

    expect(await screen.findByRole("heading", { name: /sign in to your pages/i })).toBeInTheDocument()
  })

  it("shows the API message when the password is wrong", async () => {
    mockApi({ meStatus: 401, loginStatus: 401 })
    renderApp("/login")

    await userEvent.type(await screen.findByLabelText(/email/i), "mira@example.com")
    await userEvent.type(screen.getByLabelText(/password/i), "wrong-password")
    await userEvent.click(screen.getByRole("button", { name: /^sign in$/i }))

    expect(await screen.findByRole("alert")).toHaveTextContent(/email or password is incorrect/i)
  })

  it("opens the account page after a successful sign-in", async () => {
    mockApi({ meStatus: 401 })
    renderApp("/login")

    await userEvent.type(await screen.findByLabelText(/email/i), "mira@example.com")
    await userEvent.type(screen.getByLabelText(/password/i), "correct-passphrase")
    await userEvent.click(screen.getByRole("button", { name: /^sign in$/i }))

    expect(await screen.findByRole("heading", { name: /hello, mira/i })).toBeInTheDocument()
    expect(screen.getByText("mira@example.com")).toBeInTheDocument()
  })
})
