import { apiClient } from "@/lib/api-client"
import type {
  NotificationListResponse,
  NotificationPublic,
  UnreadCountResponse,
} from "@/types/notification"

export function listNotifications(page = 1, perPage = 20) {
  return apiClient.get<NotificationListResponse>(
    `/notifications?page=${page}&per_page=${perPage}`,
  )
}

export function fetchUnreadCount() {
  return apiClient.get<UnreadCountResponse>("/notifications/unread-count")
}

export function markNotificationRead(id: string) {
  return apiClient.post<NotificationPublic>(`/notifications/${id}/read`)
}

export function markAllNotificationsRead() {
  return apiClient.post<UnreadCountResponse>("/notifications/read-all")
}

export function deleteNotification(id: string) {
  return apiClient.delete<void>(`/notifications/${id}`)
}
