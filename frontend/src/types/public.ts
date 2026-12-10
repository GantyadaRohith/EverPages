/** Wire types for the public guest flow. */

export type Relationship =
  | "friend"
  | "best_friend"
  | "classmate"
  | "family"
  | "colleague"
  | "someone_special"
  | "other"

export interface PublicDiaryInfo {
  title: string
  owner_display_name: string
  introduction: string | null
  cover_theme: string
  allow_anonymous: boolean
  requires_password: boolean
  show_entries_publicly: boolean
  moderation_enabled: boolean
  form_token: string
}

export interface PublicEntry {
  contributor_name: string | null
  relationship: Relationship
  message_title: string | null
  message_content: string
  signature: string | null
  associated_memory_date: string | null
  created_at: string
}

export interface PublicEntryListResponse {
  data: PublicEntry[]
  meta: {
    page: number
    per_page: number
    total: number
    has_more: boolean
  }
}

export interface PublicContributionInput {
  contributor_name?: string
  relationship: Relationship
  message_title?: string
  message_content: string
  signature?: string
  associated_memory_date?: string
  displayed_anonymously: boolean
  unlock_at?: string
  website?: string
  form_token: string
  turnstile_token?: string
}

export interface PublicContributionResponse {
  status: "received"
  pending_approval: boolean
}

export const relationshipLabels: Record<Relationship, string> = {
  friend: "Friend",
  best_friend: "Best friend",
  classmate: "Classmate",
  family: "Family",
  colleague: "Colleague",
  someone_special: "Someone special",
  other: "Other",
}
