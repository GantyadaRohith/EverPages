import { Link } from "react-router-dom"

import { cn } from "@/lib/utils"

interface LogoProps {
  className?: string
  withWordmark?: boolean
}

/** Book-and-page mark with a serif wordmark. */
export function Logo({ className, withWordmark = true }: LogoProps) {
  return (
    <Link
      to="/"
      className={cn("group inline-flex items-center gap-2.5", className)}
      aria-label="EverPages home"
    >
      <span className="flex size-9 items-center justify-center rounded-lg border border-beige-dark/50 bg-parchment-100 shadow-paper transition-transform group-hover:-rotate-2">
        <svg viewBox="0 0 24 24" className="size-5" aria-hidden="true">
          <path
            d="M4.5 4.5h9a3 3 0 0 1 3 3v11a3 3 0 0 0-3-3h-9z"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.4"
            strokeLinejoin="round"
            className="text-brown"
          />
          <path d="M9 8h5M9 11h3" stroke="#C08C86" strokeWidth="1.4" strokeLinecap="round" />
        </svg>
      </span>
      {withWordmark && (
        <span className="font-serif text-xl font-medium tracking-tight text-brown-ink">
          Ever<span className="text-rose-dark">Pages</span>
        </span>
      )}
    </Link>
  )
}
