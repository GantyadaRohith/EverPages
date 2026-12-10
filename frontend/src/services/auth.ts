import { apiClient } from "@/lib/api-client"
import type { AuthSessionResponse, MessageResponse, UserPublic } from "@/types/auth"

export interface RegisterInput {
  email: string
  username: string
  display_name: string
  password: string
}

/** Start a session. The API sets the HTTP-only cookie. */
export function loginRequest(email: string, password: string) {
  return apiClient.post<AuthSessionResponse>("/auth/login", { email, password })
}

/** Create an account. The API sets the HTTP-only cookie. */
export function registerRequest(payload: RegisterInput) {
  return apiClient.post<AuthSessionResponse>("/auth/register", payload)
}

export function logoutRequest() {
  return apiClient.post<MessageResponse>("/auth/logout")
}

/** Return the signed-in user, or reject with a 401 ApiError. */
export function fetchCurrentUser() {
  return apiClient.get<UserPublic>("/auth/me")
}

export function requestPasswordReset(email: string) {
  return apiClient.post<MessageResponse>("/auth/password-reset/request", { email })
}

export function confirmPasswordReset(token: string, newPassword: string) {
  return apiClient.post<MessageResponse>("/auth/password-reset/confirm", {
    token,
    new_password: newPassword,
  })
}

export function verifyEmailToken(token: string) {
  return apiClient.post<MessageResponse>("/auth/verify-email", { token })
}
