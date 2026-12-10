import type { PaginationMeta } from "@/types/diary"

export interface CapsulePublic {
  id: string
  diary_id: string
  title: string
  unlock_at: string
  is_locked: boolean
  content: string | null
  created_at: string
}

export interface CapsuleListResponse {
  data: CapsulePublic[]
  meta: PaginationMeta
}

export interface CapsuleCreateInput {
  diary_id: string
  title: string
  content: string
  unlock_at: string
}
