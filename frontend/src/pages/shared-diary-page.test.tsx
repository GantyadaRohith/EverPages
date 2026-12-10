import { render, screen } from "@testing-library/react"
import { createMemoryRouter, RouterProvider } from "react-router-dom"
import { describe, expect, it } from "vitest"

import { SharedDiaryPage } from "@/pages/shared-diary-page"

describe("SharedDiaryPage", () => {
  it("sends an old /d link to the public book route", async () => {
    const router = createMemoryRouter(
      [
        { path: "/d/:slug", element: <SharedDiaryPage /> },
        { path: "/book/:slug", element: <p>Public book</p> },
      ],
      { initialEntries: ["/d/summer-of-2026"] },
    )
    render(<RouterProvider router={router} />)

    expect(await screen.findByText("Public book")).toBeInTheDocument()
  })
})
