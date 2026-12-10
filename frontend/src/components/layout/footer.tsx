import { config } from "@/lib/config"

export function Footer() {
  return (
    <footer className="border-t border-beige/60 bg-parchment-100/60">
      <div className="container flex flex-col gap-2 py-8 text-sm text-brown-soft sm:flex-row sm:items-center sm:justify-between">
        <p className="font-serif text-base text-brown-muted">
          Written slowly. Kept for always.
        </p>
        <p>
          {config.appName} · Milestone 1 foundation · {new Date().getFullYear()}
        </p>
      </div>
    </footer>
  )
}
