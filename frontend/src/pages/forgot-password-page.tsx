import { useState, type FormEvent } from "react"
import { Link } from "react-router-dom"

import { AuthLayout } from "@/components/auth/auth-layout"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { requestPasswordReset } from "@/services/auth"

export function ForgotPasswordPage() {
  const [email, setEmail] = useState("")
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [pending, setPending] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)
    setMessage(null)
    setPending(true)
    try {
      const response = await requestPasswordReset(email.trim())
      setMessage(response.message)
      setEmail("")
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not send the reset request.")
    } finally {
      setPending(false)
    }
  }

  return (
    <AuthLayout
      eyebrow="A way back in"
      title="Forgot your password?"
      subtitle="Tell us your email. If an account exists, a reset link is on its way."
      footer={
        <>
          Remembered it?{" "}
          <Link to="/login" className="text-rose-dark underline-offset-4 hover:underline">
            Sign in
          </Link>
        </>
      }
    >
      <form onSubmit={handleSubmit} className="space-y-4" noValidate>
        <div className="space-y-1.5">
          <label htmlFor="reset-email" className="text-sm font-medium text-brown">
            Email
          </label>
          <Input
            id="reset-email"
            type="email"
            autoComplete="email"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            placeholder="you@example.com"
          />
        </div>

        {message && (
          <p className="rounded-md border border-rose/25 bg-rose/10 px-3 py-2 text-sm text-brown" role="status">
            {message}
          </p>
        )}

        {error && (
          <p className="text-sm text-destructive" role="alert">
            {error}
          </p>
        )}

        <Button type="submit" className="w-full" disabled={pending}>
          {pending ? "Sending…" : "Send reset link"}
        </Button>

        <p className="text-xs leading-relaxed text-brown-soft">
          In development the API writes the reset token to its log, because no
          mail provider is configured.
        </p>
      </form>
    </AuthLayout>
  )
}
