/** Wire types for diary endpoints. */

export type Privacy = "private" | "unlisted" | "public"
export type DiaryStatus = "draft" | "active" | "archived"

export interface DiaryPublic {
  id: string
  owner_id: string
  title: string
  slug: string
  description: string | null
  cover_theme: string
  privacy: Privacy
  status: DiaryStatus
  allow_anonymous: boolean
  requires_password: boolean
  show_entries_publicly: boolean
  moderation_enabled: boolean
  contribution_count: number
  created_at: string
  updated_at: string
}

export interface PaginationMeta {
  page: number
  per_page: number
  total: number
  has_more: boolean
}

export interface DiaryListResponse {
  data: DiaryPublic[]
  meta: PaginationMeta
}

export interface DiaryCreateInput {
  title: string
  description?: string
  privacy?: Privacy
}

export type EntryType = "note" | "memory" | "compliment" | "wish"
export type ContributionStatus = "pending" | "published" | "hidden" | "removed"
export type ContributorRelationship =
  | "friend"
  | "best_friend"
  | "classmate"
  | "family"
  | "colleague"
  | "someone_special"
  | "other"

export interface ContributionPublic {
  id: string
  diary_id: string
  author_name: string | null
  relationship: ContributorRelationship
  signature: string | null
  associated_memory_date: string | null
  displayed_anonymously: boolean
  entry_type: EntryType
  title: string | null
  content: string | null
  sealed: boolean
  unlock_at: string | null
  is_favourite: boolean
  is_read: boolean
  is_archived: boolean
  is_approved: boolean
  status: ContributionStatus
  media_ids: string[]
  created_at: string
  updated_at: string
}

export interface ContributionListResponse {
  data: ContributionPublic[]
  meta: PaginationMeta
}


