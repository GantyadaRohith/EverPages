import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react"

import {
  fetchCurrentUser,
  loginRequest,
  logoutRequest,
  registerRequest,
  type RegisterInput,
} from "@/services/auth"
import type { UserPublic } from "@/types/auth"

type AuthStatus = "loading" | "authenticated" | "anonymous"

interface AuthContextValue {
  status: AuthStatus
  user: UserPublic | null
  login: (email: string, password: string) => Promise<UserPublic>
  register: (payload: RegisterInput) => Promise<UserPublic>
  logout: () => Promise<void>
  refresh: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue | null>(null)

/** Loads the session from the API and exposes sign-in helpers. */
export function AuthProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<AuthStatus>("loading")
  const [user, setUser] = useState<UserPublic | null>(null)

  const refresh = useCallback(async () => {
    try {
      const currentUser = await fetchCurrentUser()
      setUser(currentUser)
      setStatus("authenticated")
    } catch {
      // A missing or expired cookie is the normal anonymous case.
      setUser(null)
      setStatus("anonymous")
    }
  }, [])

  useEffect(() => {
    void refresh()
  }, [refresh])

  const login = useCallback(async (email: string, password: string) => {
    const session = await loginRequest(email, password)
    setUser(session.user)
    setStatus("authenticated")
    return session.user
  }, [])

  const register = useCallback(async (payload: RegisterInput) => {
    const session = await registerRequest(payload)
    setUser(session.user)
    setStatus("authenticated")
    return session.user
  }, [])

  const logout = useCallback(async () => {
    try {
      await logoutRequest()
    } finally {
      setUser(null)
      setStatus("anonymous")
    }
  }, [])

  const value = useMemo<AuthContextValue>(
    () => ({ status, user, login, register, logout, refresh }),
    [status, user, login, register, logout, refresh],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error("useAuth must be used inside AuthProvider.")
  }
  return context
}
