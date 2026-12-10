import { apiClient } from "@/lib/api-client"
import type { LetterCreateInput, LetterListResponse, LetterPublic } from "@/types/letter"

export function listLetters(page = 1, perPage = 20) {
  return apiClient.get<LetterListResponse>(`/letters?page=${page}&per_page=${perPage}`)
}

export function createLetter(payload: LetterCreateInput) {
  return apiClient.post<LetterPublic>("/letters", payload)
}

export function cancelLetter(letterId: string) {
  return apiClient.post<LetterPublic>(`/letters/${letterId}/cancel`)
}

export function deleteLetter(letterId: string) {
  return apiClient.delete<void>(`/letters/${letterId}`)
}
