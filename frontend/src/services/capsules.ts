import { apiClient } from "@/lib/api-client"
import type {
  CapsuleCreateInput,
  CapsuleListResponse,
  CapsulePublic,
} from "@/types/capsule"

export function listCapsules(page = 1, perPage = 20) {
  return apiClient.get<CapsuleListResponse>(
    `/capsules?page=${page}&per_page=${perPage}`,
  )
}

export function createCapsule(payload: CapsuleCreateInput) {
  return apiClient.post<CapsulePublic>("/capsules", payload)
}

/** Content is returned only when the unlock date has passed. */
export function readCapsule(capsuleId: string) {
  return apiClient.get<CapsulePublic>(`/capsules/${capsuleId}`)
}

export function deleteCapsule(capsuleId: string) {
  return apiClient.delete<void>(`/capsules/${capsuleId}`)
}
