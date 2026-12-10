import { createBrowserRouter, RouterProvider } from "react-router-dom"

import { ProtectedRoute } from "@/components/auth/protected-route"
import { RootLayout } from "@/components/layout/root-layout"
import { AuthProvider } from "@/context/auth-context"
import { AccountPage } from "@/pages/account-page"
import { BookPage } from "@/pages/book-page"
import { BookSuccessPage } from "@/pages/book-success-page"
import { BookWritePage } from "@/pages/book-write-page"
import { CapsulesPage } from "@/pages/capsules-page"
import { ConnectivityPage } from "@/pages/connectivity-page"
import { HomePage } from "@/pages/home-page"
import { LettersPage } from "@/pages/letters-page"
import { LoginPage } from "@/pages/login-page"
import { NotFoundPage } from "@/pages/not-found-page"
import { OwnerDiaryPage } from "@/pages/owner-diary-page"
import { RegisterPage } from "@/pages/register-page"
import { SharedDiaryPage } from "@/pages/shared-diary-page"

const router = createBrowserRouter([
  {
    path: "/",
    element: <RootLayout />,
    errorElement: <NotFoundPage />,
    children: [
      { index: true, element: <HomePage /> },
      { path: "connection", element: <ConnectivityPage /> },
      { path: "login", element: <LoginPage /> },
      { path: "register", element: <RegisterPage /> },
      { path: "d/:slug", element: <SharedDiaryPage /> },
      { path: "book/:slug", element: <BookPage /> },
      { path: "book/:slug/write", element: <BookWritePage /> },
      { path: "book/:slug/success", element: <BookSuccessPage /> },
      {
        path: "account/diaries/:diaryId",
        element: (
          <ProtectedRoute>
            <OwnerDiaryPage />
          </ProtectedRoute>
        ),
      },
      {
        path: "account",
        element: (
          <ProtectedRoute>
            <AccountPage />
          </ProtectedRoute>
        ),
      },
      {
        path: "capsules",
        element: (
          <ProtectedRoute>
            <CapsulesPage />
          </ProtectedRoute>
        ),
      },
      {
        path: "letters",
        element: (
          <ProtectedRoute>
            <LettersPage />
          </ProtectedRoute>
        ),
      },
      { path: "*", element: <NotFoundPage /> },
    ],
  },
])

export function App() {
  return (
    <AuthProvider>
      <RouterProvider router={router} />
    </AuthProvider>
  )
}
