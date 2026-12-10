import { apiClient } from "@/lib/api-client"
import type {
  ContributionListResponse,
  ContributionPublic,
  DiaryPublic,
  PaginationMeta,
} from "@/types/diary"

export interface OwnerFilters {
  page?: number
  perPage?: number
  q?: string
  relationship?: string
  anonymousOnly?: boolean
  favouritesOnly?: boolean
  unreadOnly?: boolean
  archived?: boolean | null
  pendingOnly?: boolean
}

export function readOwnDiary(diaryId: string) {
  return apiClient.get<DiaryPublic>(`/diaries/${diaryId}`)
}

export function updateOwnDiary(
  diaryId: string,
  payload: Partial<{
    title: string
    description: string | null
    allow_anonymous: boolean
    show_entries_publicly: boolean
    moderation_enabled: boolean
    password: string
    privacy: "private" | "unlisted" | "public"
  }>,
) {
  return apiClient.patch<DiaryPublic>(`/diaries/${diaryId}`, payload)
}

export function deleteOwnDiary(diaryId: string) {
  return apiClient.delete<void>(`/diaries/${diaryId}`)
}

export function listOwnerContributions(diaryId: string, filters: OwnerFilters = {}) {
  const params = new URLSearchParams()
  params.set("page", String(filters.page ?? 1))
  params.set("per_page", String(filters.perPage ?? 20))
  if (filters.q) params.set("q", filters.q)
  if (filters.relationship) params.set("relationship", filters.relationship)
  if (filters.anonymousOnly) params.set("anonymous_only", "true")
  if (filters.favouritesOnly) params.set("favourites_only", "true")
  if (filters.unreadOnly) params.set("unread_only", "true")
  if (filters.pendingOnly) params.set("pending_only", "true")
  if (filters.archived !== null && filters.archived !== undefined) {
    params.set("archived", String(filters.archived))
  }
  return apiClient.get<ContributionListResponse>(
    `/diaries/${diaryId}/contributions?${params.toString()}`,
  )
}

export function setContributionFlags(
  diaryId: string,
  contributionId: string,
  flags: Partial<{
    is_favourite: boolean
    is_read: boolean
    is_archived: boolean
    is_approved: boolean
  }>,
) {
  return apiClient.patch<ContributionPublic>(
    `/diaries/${diaryId}/contributions/${contributionId}/flags`,
    flags,
  )
}

export function deleteContribution(diaryId: string, contributionId: string) {
  return apiClient.delete<void>(
    `/diaries/${diaryId}/contributions/${contributionId}`,
  )
}

export type { PaginationMeta }
