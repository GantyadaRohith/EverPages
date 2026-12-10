import { useCallback, useEffect, useState } from "react"
import { Link, useNavigate } from "react-router-dom"
import { Bell, CheckCheck, Loader2, Trash2 } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { formatDateTime } from "@/lib/utils"
import {
  deleteNotification,
  listNotifications,
  markAllNotificationsRead,
  markNotificationRead,
} from "@/services/notifications"
import type { NotificationPublic } from "@/types/notification"

export function NotificationsPage() {
  const navigate = useNavigate()
  const [items, setItems] = useState<NotificationPublic[]>([])
  const [unread, setUnread] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const response = await listNotifications(1, 50)
      setItems(response.data)
      setUnread(response.unread_count)
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not load notifications.")
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void load()
  }, [load])

  async function open(notification: NotificationPublic) {
    if (!notification.read_at) {
      try {
        await markNotificationRead(notification.id)
        setUnread((current) => Math.max(0, current - 1))
      } catch {
        // Reading the link still works if the read flag fails.
      }
    }
    if (notification.link) {
      navigate(notification.link)
    } else {
      await load()
    }
  }

  async function readAll() {
    setBusy(true)
    try {
      await markAllNotificationsRead()
      setUnread(0)
      setItems((current) =>
        current.map((item) => ({
          ...item,
          read_at: item.read_at ?? new Date().toISOString(),
        })),
      )
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not update notifications.")
    } finally {
      setBusy(false)
    }
  }

  async function remove(notification: NotificationPublic) {
    try {
      await deleteNotification(notification.id)
      setItems((current) => current.filter((item) => item.id !== notification.id))
      if (!notification.read_at) setUnread((current) => Math.max(0, current - 1))
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not delete the notification.")
    }
  }

  return (
    <div className="container max-w-3xl py-12">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="eyebrow">Your pages</p>
          <h1 className="mt-2 flex items-center gap-2 text-4xl font-light">
            <Bell className="size-6 text-rose-dark" aria-hidden="true" />
            Notifications
          </h1>
          <p className="mt-2 text-sm text-brown-muted">
            {unread > 0 ? `${unread} unread` : "All caught up."}
          </p>
        </div>
        <Button
          variant="outline"
          size="sm"
          disabled={busy || unread === 0}
          onClick={() => void readAll()}
        >
          <CheckCheck className="size-3.5" aria-hidden="true" />
          Mark all read
        </Button>
      </header>

      {loading && (
        <p className="mt-8 flex items-center gap-2 text-sm text-brown-soft" role="status">
          <Loader2 className="size-4 animate-spin" aria-hidden="true" />
          Gathering your news…
        </p>
      )}

      {error && (
        <p className="mt-6 text-sm text-destructive" role="alert">
          {error}
        </p>
      )}

      {!loading && items.length === 0 && !error && (
        <Card className="mt-8">
          <CardContent className="p-6 text-sm leading-relaxed text-brown-muted">
            Nothing new yet. When someone leaves a memory, or a capsule opens, it
            will appear here.
          </CardContent>
        </Card>
      )}

      <ul className="mt-8 space-y-3">
        {items.map((notification) => (
          <li
            key={notification.id}
            className={`paper-texture paper-edge rounded-lg p-5 ${
              notification.read_at ? "opacity-80" : ""
            }`}
          >
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div>
                <p className="font-serif text-lg text-brown-ink">{notification.title}</p>
                <p className="mt-1 text-xs text-brown-soft">
                  {formatDateTime(notification.created_at)}
                </p>
              </div>
              {!notification.read_at && <Badge variant="rose">New</Badge>}
            </div>
            <p className="mt-2 text-sm leading-relaxed text-brown-muted">
              {notification.body}
            </p>
            <div className="mt-3 flex flex-wrap gap-2">
              <Button size="sm" variant="outline" onClick={() => void open(notification)}>
                {notification.link ? "Open" : "Mark read"}
              </Button>
              <Button
                size="sm"
                variant="ghost"
                onClick={() => void remove(notification)}
                aria-label={`Delete ${notification.title}`}
              >
                <Trash2 className="size-3.5" aria-hidden="true" />
                Delete
              </Button>
            </div>
          </li>
        ))}
      </ul>

      <p className="mt-8 text-center text-sm text-brown-muted">
        <Link to="/account" className="text-rose-dark underline-offset-4 hover:underline">
          Back to your diaries
        </Link>
      </p>
    </div>
  )
}
