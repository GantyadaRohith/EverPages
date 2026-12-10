import { createBrowserRouter, RouterProvider } from "react-router-dom"

import { RootLayout } from "@/components/layout/root-layout"
import { ConnectivityPage } from "@/pages/connectivity-page"
import { HomePage } from "@/pages/home-page"
import { NotFoundPage } from "@/pages/not-found-page"

const router = createBrowserRouter([
  {
    path: "/",
    element: <RootLayout />,
    errorElement: <NotFoundPage />,
    children: [
      { index: true, element: <HomePage /> },
      { path: "connection", element: <ConnectivityPage /> },
      { path: "*", element: <NotFoundPage /> },
    ],
  },
])

export function App() {
  return <RouterProvider router={router} />
}
