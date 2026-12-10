import { useEffect, useState } from "react"
import { NavLink, useLocation, useNavigate } from "react-router-dom"
import { Bell } from "lucide-react"

import { Logo } from "@/components/shared/logo"
import { Button } from "@/components/ui/button"
import { useAuth } from "@/context/auth-context"
import { cn } from "@/lib/utils"
import { fetchUnreadCount } from "@/services/notifications"

interface NavItem {
  to: string
  label: string
  end?: boolean
  hideOnMobile?: boolean
}

// The logo opens Home on a phone, so the two text links stay on wider screens.
const baseLinks: NavItem[] = [
  { to: "/", label: "Home", end: true, hideOnMobile: true },
  { to: "/connection", label: "Connection check", hideOnMobile: true },
]

export function Header() {
  const { status, user, logout } = useAuth()
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const [unread, setUnread] = useState(0)
  // A guest book never asks a visitor to sign in.
  const onPublicBook = pathname.startsWith("/book/")

  useEffect(() => {
    if (status !== "authenticated") {
      setUnread(0)
      return
    }
    let active = true
    fetchUnreadCount()
      .then((response) => {
        if (active) setUnread(response.unread_count)
      })
      .catch(() => {
        if (active) setUnread(0)
      })
    return () => {
      active = false
    }
  }, [status, pathname])

  async function handleSignOut() {
    // Leave the protected page before the status changes, so the route guard
    // does not race this navigation.
    navigate("/", { replace: true })
    await logout()
  }

  return (
    <header className="sticky top-0 z-40 border-b border-beige/60 bg-ivory/85 backdrop-blur-sm">
      <div className="container flex h-16 items-center justify-between gap-2 sm:gap-4">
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
                  link.hideOnMobile && "hidden sm:inline-flex",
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
              to="/notifications"
              aria-label={unread > 0 ? `Notifications, ${unread} unread` : "Notifications"}
              className={({ isActive }) =>
                cn(
                  "relative inline-flex items-center justify-center rounded-full p-1.5 transition-colors sm:p-2",
                  isActive
                    ? "bg-parchment-200 text-brown-ink"
                    : "text-brown-muted hover:bg-parchment-200/60 hover:text-brown",
                )
              }
            >
              <Bell className="size-4" aria-hidden="true" />
              {unread > 0 && (
                <span className="absolute right-0.5 top-0.5 inline-flex min-w-4 items-center justify-center rounded-full bg-rose px-1 text-[0.6rem] font-medium leading-4 text-ivory">
                  {unread > 9 ? "9+" : unread}
                </span>
              )}
            </NavLink>
          )}

          {status === "authenticated" && (
            <NavLink
              to="/account"
              className={({ isActive }) =>
                cn(
                  "rounded-full px-2 py-1.5 text-sm transition-colors sm:px-3",
                  isActive
                    ? "bg-parchment-200 text-brown-ink"
                    : "text-brown-muted hover:bg-parchment-200/60 hover:text-brown",
                )
              }
            >
              <span className="sm:hidden">Pages</span>
              <span className="hidden sm:inline">My diaries</span>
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
              <Button
                size="sm"
                variant="ghost"
                className="px-2 sm:px-3.5"
                onClick={() => void handleSignOut()}
              >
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
