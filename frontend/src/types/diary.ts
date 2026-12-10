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
