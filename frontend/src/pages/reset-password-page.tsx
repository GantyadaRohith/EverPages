import { useState, type FormEvent } from "react"
import { Link, useSearchParams } from "react-router-dom"

import { AuthLayout } from "@/components/auth/auth-layout"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { confirmPasswordReset } from "@/services/auth"

export function ResetPasswordPage() {
  const [params] = useSearchParams()
  const token = params.get("token") ?? ""

  const [password, setPassword] = useState("")
  const [repeat, setRepeat] = useState("")
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [pending, setPending] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)
    setMessage(null)
    if (!token) {
      setError("This reset link has no token. Request a new one.")
      return
    }
    if (password.length < 8) {
      setError("Use at least 8 characters.")
      return
    }
    if (password !== repeat) {
      setError("The two passwords do not match.")
      return
    }
    setPending(true)
    try {
      const response = await confirmPasswordReset(token, password)
      setMessage(response.message)
      setPassword("")
      setRepeat("")
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not reset the password.")
    } finally {
      setPending(false)
    }
  }

  return (
    <AuthLayout
      eyebrow="A new key"
      title="Choose a new password"
      subtitle="Every other session is signed out when the password changes."
      footer={
        <>
          Need a new link?{" "}
          <Link to="/forgot-password" className="text-rose-dark underline-offset-4 hover:underline">
            Request another
          </Link>
        </>
      }
    >
      <form onSubmit={handleSubmit} className="space-y-4" noValidate>
        <div className="space-y-1.5">
          <label htmlFor="new-password" className="text-sm font-medium text-brown">
            New password
          </label>
          <Input
            id="new-password"
            type="password"
            autoComplete="new-password"
            minLength={8}
            required
            value={password}
            onChange={(event) => setPassword(event.target.value)}
          />
        </div>

        <div className="space-y-1.5">
          <label htmlFor="repeat-password" className="text-sm font-medium text-brown">
            Repeat password
          </label>
          <Input
            id="repeat-password"
            type="password"
            autoComplete="new-password"
            minLength={8}
            required
            value={repeat}
            onChange={(event) => setRepeat(event.target.value)}
          />
        </div>

        {message && (
          <div className="space-y-2" role="status">
            <p className="rounded-md border border-rose/25 bg-rose/10 px-3 py-2 text-sm text-brown">
              {message}
            </p>
            <Link to="/login" className="text-sm text-rose-dark underline-offset-4 hover:underline">
              Sign in with the new password
            </Link>
          </div>
        )}

        {error && (
          <p className="text-sm text-destructive" role="alert">
            {error}
          </p>
        )}

        <Button type="submit" className="w-full" disabled={pending}>
          {pending ? "Saving…" : "Save new password"}
        </Button>
      </form>
    </AuthLayout>
  )
}
