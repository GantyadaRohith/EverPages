import { apiClient } from "@/lib/api-client"
import type {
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


export type { PaginationMeta }
