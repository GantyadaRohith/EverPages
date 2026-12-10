import { NavLink, useLocation, useNavigate } from "react-router-dom"

import { Logo } from "@/components/shared/logo"
import { Button } from "@/components/ui/button"
import { useAuth } from "@/context/auth-context"
import { cn } from "@/lib/utils"

interface NavItem {
  to: string
  label: string
  end?: boolean
}

const baseLinks: NavItem[] = [
  { to: "/", label: "Home", end: true },
  { to: "/connection", label: "Connection check" },
]

export function Header() {
  const { status, user, logout } = useAuth()
  const navigate = useNavigate()
  const { pathname } = useLocation()
  // A guest book never asks a visitor to sign in.
  const onPublicBook = pathname.startsWith("/book/")

  async function handleSignOut() {
    // Leave the protected page before the status changes, so the route guard
    // does not race this navigation.
    navigate("/", { replace: true })
    await logout()
  }

  return (
    <header className="sticky top-0 z-40 border-b border-beige/60 bg-ivory/85 backdrop-blur-sm">
      <div className="container flex h-16 items-center justify-between gap-4">
        <Logo />
        <nav aria-label="Main" className="flex items-center gap-1 sm:gap-2">
          {baseLinks.map((link) => (
            <NavLink
              key={link.to}
              to={link.to}
              end={link.end ?? false}
              className={({ isActive }) =>
                cn(
                  "rounded-full px-3 py-1.5 text-sm transition-colors",
                  isActive
                    ? "bg-parchment-200 text-brown-ink"
                    : "text-brown-muted hover:bg-parchment-200/60 hover:text-brown",
                )
              }
            >
              {link.label}
            </NavLink>
          ))}

          {status === "authenticated" && (
            <NavLink
              to="/account"
              className={({ isActive }) =>
                cn(
                  "rounded-full px-3 py-1.5 text-sm transition-colors",
                  isActive
                    ? "bg-parchment-200 text-brown-ink"
                    : "text-brown-muted hover:bg-parchment-200/60 hover:text-brown",
                )
              }
            >
              My diaries
            </NavLink>
          )}

          {status === "loading" && (
            <span className="px-3 text-sm text-brown-soft" aria-hidden="true">
              …
            </span>
          )}

          {status === "authenticated" && (
            <div className="ml-1 flex items-center gap-2 border-l border-beige/70 pl-2">
              <span className="hidden text-sm text-brown-muted sm:inline">
                {user?.display_name}
              </span>
              <Button size="sm" variant="ghost" onClick={() => void handleSignOut()}>
                Sign out
              </Button>
            </div>
          )}

          {status === "anonymous" && !onPublicBook && (
            <Button asChild size="sm">
              <NavLink to="/login">Sign in</NavLink>
            </Button>
          )}
        </nav>
      </div>
    </header>
  )
}
