import { apiClient } from "@/lib/api-client"
import type {
  ContributionCreateInput,
  ContributionListResponse,
  ContributionPublic,
  DiaryCreateInput,
  DiaryListResponse,
  DiaryPublic,
  PaginationMeta,
} from "@/types/diary"

export function listDiaries(page = 1, perPage = 10) {
  return apiClient.get<DiaryListResponse>(
    `/diaries?page=${page}&per_page=${perPage}`,
  )
}

export function createDiary(payload: DiaryCreateInput) {
  return apiClient.post<DiaryPublic>("/diaries", payload)
}

export function readSharedDiary(slug: string) {
  return apiClient.get<DiaryPublic>(`/diaries/public/${encodeURIComponent(slug)}`)
}

export function listContributions(diaryId: string, page = 1, perPage = 20) {
  return apiClient.get<ContributionListResponse>(
    `/diaries/${diaryId}/contributions?page=${page}&per_page=${perPage}`,
  )
}

export function createContribution(diaryId: string, payload: ContributionCreateInput) {
  return apiClient.post<ContributionPublic>(
    `/diaries/${diaryId}/contributions`,
    payload,
  )
}

export type { PaginationMeta }
