/** Wire types for notifications. */

import type { PaginationMeta } from "@/types/diary"

export type NotificationType = "contribution" | "capsule" | "letter" | "system"

export interface NotificationPublic {
  id: string
  type: NotificationType
  title: string
  body: string
  link: string | null
  read_at: string | null
  created_at: string
}

export interface NotificationListResponse {
  data: NotificationPublic[]
  meta: PaginationMeta
  unread_count: number
}

export interface UnreadCountResponse {
  unread_count: number
}
