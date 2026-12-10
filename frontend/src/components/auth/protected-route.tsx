import type { ReactNode } from "react"
import { Navigate, useLocation } from "react-router-dom"

import { useAuth } from "@/context/auth-context"

/** Sends anonymous visitors to the sign-in page and waits for the session. */
export function ProtectedRoute({ children }: { children: ReactNode }) {
  const { status } = useAuth()
  const location = useLocation()

  if (status === "loading") {
    return (
      <div className="container flex min-h-[50vh] items-center justify-center">
        <p className="font-serif text-lg italic text-brown-soft" role="status">
          Opening your pages…
        </p>
      </div>
    )
  }

  if (status !== "authenticated") {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />
  }

  return <>{children}</>
}
