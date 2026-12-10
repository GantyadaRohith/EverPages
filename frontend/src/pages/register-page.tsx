import { useState, type FormEvent } from "react"
import { Link, useNavigate } from "react-router-dom"

import { AuthLayout } from "@/components/auth/auth-layout"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { useAuth } from "@/context/auth-context"

export function RegisterPage() {
  const { register } = useAuth()
  const navigate = useNavigate()

  const [displayName, setDisplayName] = useState("")
  const [username, setUsername] = useState("")
  const [email, setEmail] = useState("")
  const [password, setPassword] = useState("")
  const [error, setError] = useState<string | null>(null)
  const [pending, setPending] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)

    if (password.length < 8) {
      setError("Use at least 8 characters for your password.")
      return
    }

    setPending(true)
    try {
      await register({
        email: email.trim(),
        username: username.trim(),
        display_name: displayName.trim(),
        password,
      })
      navigate("/account", { replace: true })
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not create the account.")
    } finally {
      setPending(false)
    }
  }

  return (
    <AuthLayout
      eyebrow="A new page"
      title="Start your first diary"
      subtitle="A quiet place for the words your friends want you to keep."
      footer={
        <>
          Already have an account?{" "}
          <Link to="/login" className="text-rose-dark underline-offset-4 hover:underline">
            Sign in
          </Link>
        </>
      }
    >
      <form onSubmit={handleSubmit} className="space-y-4" noValidate>
        <div className="space-y-1.5">
          <label htmlFor="displayName" className="text-sm font-medium text-brown">
            Your name
          </label>
          <Input
            id="displayName"
            name="displayName"
            autoComplete="name"
            required
            maxLength={60}
            value={displayName}
            onChange={(event) => setDisplayName(event.target.value)}
            placeholder="Mira"
          />
        </div>

        <div className="space-y-1.5">
          <label htmlFor="username" className="text-sm font-medium text-brown">
            Username
          </label>
          <Input
            id="username"
            name="username"
            autoComplete="username"
            required
            minLength={3}
            maxLength={32}
            pattern="[A-Za-z0-9_]+"
            title="Letters, numbers and underscores only"
            value={username}
            onChange={(event) => setUsername(event.target.value)}
            placeholder="mira_writes"
          />
        </div>

        <div className="space-y-1.5">
          <label htmlFor="email" className="text-sm font-medium text-brown">
            Email
          </label>
          <Input
            id="email"
            name="email"
            type="email"
            autoComplete="email"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            placeholder="you@example.com"
          />
        </div>

        <div className="space-y-1.5">
          <label htmlFor="password" className="text-sm font-medium text-brown">
            Password
          </label>
          <Input
            id="password"
            name="password"
            type="password"
            autoComplete="new-password"
            required
            minLength={8}
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            placeholder="At least 8 characters"
          />
        </div>

        {error && (
          <p className="rounded-md border border-destructive/25 bg-destructive/5 px-3 py-2 text-sm text-destructive" role="alert">
            {error}
          </p>
        )}

        <Button type="submit" className="w-full" disabled={pending}>
          {pending ? "Creating your pages…" : "Create account"}
        </Button>
      </form>
    </AuthLayout>
  )
}
