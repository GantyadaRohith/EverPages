import { apiClient } from "@/lib/api-client"
import type {
  PublicContributionInput,
  PublicContributionResponse,
  PublicDiaryInfo,
  PublicEntryListResponse,
} from "@/types/public"

export function getPublicDiary(slug: string) {
  return apiClient.get<PublicDiaryInfo>(`/public/diaries/${encodeURIComponent(slug)}`)
}

export function unlockPublicDiary(slug: string, password: string) {
  return apiClient.post<{ message: string }>(
    `/public/diaries/${encodeURIComponent(slug)}/unlock`,
    { password },
  )
}

export function submitPublicContribution(
  slug: string,
  payload: PublicContributionInput,
) {
  return apiClient.post<PublicContributionResponse>(
    `/public/diaries/${encodeURIComponent(slug)}/contributions`,
    payload,
  )
}

export function listPublicEntries(slug: string, page = 1, perPage = 20) {
  return apiClient.get<PublicEntryListResponse>(
    `/public/diaries/${encodeURIComponent(slug)}/contributions?page=${page}&per_page=${perPage}`,
  )
}
