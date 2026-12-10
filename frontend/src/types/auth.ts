/** Wire types for authentication endpoints. */

export interface UserPublic {
  id: string
  email: string
  username: string
  display_name: string
  avatar_url: string | null
  bio: string | null
  is_verified: boolean
  created_at: string
}

export interface AuthSessionResponse {
  user: UserPublic
  session_expires_at: string
}

export interface MessageResponse {
  message: string
}
