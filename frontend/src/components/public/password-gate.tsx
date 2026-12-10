import { useState, type FormEvent } from "react"
import { Lock } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { ApiError } from "@/lib/api-client"
import { unlockPublicDiary } from "@/services/public"

interface PasswordGateProps {
  slug: string
  title?: string
  onUnlocked: () => void
}

/** Small gate shown when the API answers 401 with requires_password. */
export function PasswordGate({ slug, title, onUnlocked }: PasswordGateProps) {
  const [password, setPassword] = useState("")
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!password) {
      setError("Type the password to open this book.")
      return
    }
    setError(null)
    setBusy(true)
    try {
      await unlockPublicDiary(slug, password)
      setPassword("")
      onUnlocked()
    } catch (caught) {
      if (caught instanceof ApiError && caught.status === 429) {
        setError("Too many tries. Please wait a few minutes and try again.")
      } else if (caught instanceof ApiError && caught.status === 401) {
        setError("That password is not correct.")
      } else {
        setError(caught instanceof Error ? caught.message : "Could not open the book.")
      }
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="container flex max-w-md flex-col items-center py-24 text-center">
      <span className="inline-flex size-11 items-center justify-center rounded-full border border-rose/25 bg-rose/10 text-rose-dark">
        <Lock className="size-4" aria-hidden="true" />
      </span>
      <h1 className="mt-4 text-3xl font-light">{title || "This book is locked."}</h1>
      <p className="mt-3 text-sm leading-relaxed text-brown-muted">
        The owner chose a password for this book. Ask them for it, then open the
        cover again.
      </p>
      <form onSubmit={handleSubmit} className="mt-7 w-full space-y-3" noValidate>
        <label htmlFor="book-password" className="sr-only">
          Book password
        </label>
        <Input
          id="book-password"
          type="password"
          value={password}
          autoComplete="current-password"
          onChange={(event) => setPassword(event.target.value)}
          placeholder="Book password"
        />
        {error && (
          <p className="text-sm text-destructive" role="alert">
            {error}
          </p>
        )}
        <Button type="submit" variant="rose" className="w-full" disabled={busy}>
          {busy ? "Opening…" : "Open this book"}
        </Button>
      </form>
    </div>
  )
}
