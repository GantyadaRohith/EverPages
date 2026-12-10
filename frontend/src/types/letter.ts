import type { PaginationMeta } from "@/types/diary"

export type LetterStatus = "scheduled" | "delivered" | "cancelled" | "failed"

export interface LetterPublic {
  id: string
  diary_id: string | null
  recipient_email: string
  subject: string
  body: string
  deliver_at: string
  status: LetterStatus
  created_at: string
}

export interface LetterListResponse {
  data: LetterPublic[]
  meta: PaginationMeta
}

export interface LetterCreateInput {
  recipient_email: string
  subject: string
  body: string
  deliver_at: string
  diary_id?: string
}
