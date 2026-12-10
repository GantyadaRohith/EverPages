import { Link } from "react-router-dom"

import { Button } from "@/components/ui/button"

export function NotFoundPage() {
  return (
    <div className="container flex max-w-xl flex-col items-center py-24 text-center">
      <p className="eyebrow">404</p>
      <h1 className="mt-3 text-4xl font-light">This page has gone quiet.</h1>
      <p className="mt-4 text-sm leading-relaxed text-brown-muted">
        The page you asked for is not here. It may have moved, or it was never written.
      </p>
      <Button asChild className="mt-8">
        <Link to="/">Return to EverPages</Link>
      </Button>
    </div>
  )
}
