import { render, screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { createMemoryRouter, RouterProvider } from "react-router-dom"
import { afterEach, describe, expect, it, vi } from "vitest"

import { ForgotPasswordPage } from "@/pages/forgot-password-page"
import { ResetPasswordPage } from "@/pages/reset-password-page"
import { VerifyEmailPage } from "@/pages/verify-email-page"

function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  })
}

function mockApi(handler: (url: string) => Response) {
  const fetchMock = vi.fn((input: RequestInfo | URL) =>
    Promise.resolve(handler(String(input))),
  )
  vi.stubGlobal("fetch", fetchMock)
  return fetchMock
}

function renderAt(_element: React.ReactNode, path: string) {
  const router = createMemoryRouter(
    [
      { path: "/forgot-password", element: <ForgotPasswordPage /> },
      { path: "/reset-password", element: <ResetPasswordPage /> },
      { path: "/verify-email", element: <VerifyEmailPage /> },
      { path: "/login", element: <p>Login page</p> },
      { path: "/account", element: <p>Account page</p> },
    ],
    { initialEntries: [path] },
  )
  return render(<RouterProvider router={router} />)
}

afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe("account recovery", () => {
  it("requests a reset link without saying whether the account exists", async () => {
    mockApi(() =>
      jsonResponse({
        message: "If that email has an account, a reset link is on its way.",
      }),
    )
    renderAt(<ForgotPasswordPage />, "/forgot-password")

    await userEvent.type(screen.getByLabelText(/email/i), "mira@example.com")
    await userEvent.click(screen.getByRole("button", { name: /send reset link/i }))

    expect(await screen.findByRole("status")).toHaveTextContent(
      /if that email has an account/i,
    )
  })

  it("rejects two different passwords, then accepts a match", async () => {
    mockApi(() =>
      jsonResponse({ message: "Your password is updated. Please sign in again." }),
    )
    renderAt(
      <ResetPasswordPage />,
      "/reset-password?token=abcdefghijklmnopqrstuvwxyz",
    )

    await userEvent.type(screen.getByLabelText(/^new password$/i), "a-long-passphrase")
    await userEvent.type(screen.getByLabelText(/repeat password/i), "another-passphrase")
    await userEvent.click(screen.getByRole("button", { name: /save new password/i }))
    expect(await screen.findByRole("alert")).toHaveTextContent(/do not match/i)

    await userEvent.clear(screen.getByLabelText(/repeat password/i))
    await userEvent.type(screen.getByLabelText(/repeat password/i), "a-long-passphrase")
    await userEvent.click(screen.getByRole("button", { name: /save new password/i }))

    expect(await screen.findByRole("status")).toHaveTextContent(/password is updated/i)
  })

  it("verifies an email token and shows the result", async () => {
    mockApi(() => jsonResponse({ message: "Your email address is verified." }))
    renderAt(<VerifyEmailPage />, "/verify-email?token=abcdefghijklmnopqrstuvwxyz")

    expect(
      await screen.findByRole("heading", { name: /your email is verified/i }),
    ).toBeInTheDocument()
  })
})
