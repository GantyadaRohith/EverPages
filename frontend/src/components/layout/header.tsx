import { NavLink } from "react-router-dom"

import { Logo } from "@/components/shared/logo"
import { cn } from "@/lib/utils"

const links = [
  { to: "/", label: "Home", end: true },
  { to: "/connection", label: "Connection check" },
] as const

export function Header() {
  return (
    <header className="sticky top-0 z-40 border-b border-beige/60 bg-ivory/85 backdrop-blur-sm">
      <div className="container flex h-16 items-center justify-between gap-6">
        <Logo />
        <nav aria-label="Main" className="flex items-center gap-1 sm:gap-2">
          {links.map((link) => (
            <NavLink
              key={link.to}
              to={link.to}
              end={"end" in link ? link.end : false}
              className={({ isActive }) =>
                cn(
                  "rounded-full px-3.5 py-1.5 text-sm transition-colors",
                  isActive
                    ? "bg-parchment-200 text-brown-ink"
                    : "text-brown-muted hover:bg-parchment-200/60 hover:text-brown",
                )
              }
            >
              {link.label}
            </NavLink>
          ))}
        </nav>
      </div>
    </header>
  )
}
