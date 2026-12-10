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

export interface ContributionPublic {
  id: string
  diary_id: string
  author_id: string | null
  author_name: string
  entry_type: EntryType
  title: string | null
  content: string
  status: ContributionStatus
  media_ids: string[]
  created_at: string
  updated_at: string
}

export interface ContributionListResponse {
  data: ContributionPublic[]
  meta: PaginationMeta
}

export interface ContributionCreateInput {
  content: string
  entry_type?: EntryType
  title?: string
  author_name?: string
}
