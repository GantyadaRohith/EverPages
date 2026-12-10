import { useEffect, useRef, useState } from "react"
import { Link, useSearchParams } from "react-router-dom"
import { BadgeCheck, Loader2, TriangleAlert } from "lucide-react"

import { Button } from "@/components/ui/button"
import { verifyEmailToken } from "@/services/auth"

type State = "working" | "done" | "failed"

export function VerifyEmailPage() {
  const [params] = useSearchParams()
  const token = params.get("token") ?? ""
  const [state, setState] = useState<State>("working")
  const [message, setMessage] = useState("Checking your link…")
  const started = useRef(false)

  useEffect(() => {
    if (started.current) return
    started.current = true
    if (!token) {
      setState("failed")
      setMessage("This link has no token. Use the latest link from your email.")
      return
    }
    verifyEmailToken(token)
      .then((response) => {
        setState("done")
        setMessage(response.message)
      })
      .catch((caught) => {
        setState("failed")
        setMessage(
          caught instanceof Error
            ? caught.message
            : "This verification link is invalid or has expired.",
        )
      })
  }, [token])

  return (
    <div className="container flex max-w-md flex-col items-center py-24 text-center">
      <span className="inline-flex size-12 items-center justify-center rounded-full border border-rose/25 bg-rose/10 text-rose-dark">
        {state === "working" && <Loader2 className="size-5 animate-spin" aria-hidden="true" />}
        {state === "done" && <BadgeCheck className="size-5" aria-hidden="true" />}
        {state === "failed" && <TriangleAlert className="size-5" aria-hidden="true" />}
      </span>
      <h1 className="mt-5 text-3xl font-light">
        {state === "done" ? "Your email is verified." : "Email verification"}
      </h1>
      <p
        className={`mt-3 text-sm leading-relaxed ${
          state === "failed" ? "text-destructive" : "text-brown-muted"
        }`}
        role={state === "failed" ? "alert" : "status"}
      >
        {message}
      </p>
      <div className="mt-7 flex flex-wrap justify-center gap-3">
        <Button asChild variant="rose">
          <Link to="/account">Go to your pages</Link>
        </Button>
        <Button asChild variant="outline">
          <Link to="/login">Sign in</Link>
        </Button>
      </div>
    </div>
  )
}
