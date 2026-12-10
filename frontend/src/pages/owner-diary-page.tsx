import { useCallback, useEffect, useState, type FormEvent } from "react"
import { Link, useNavigate, useParams } from "react-router-dom"
import {
  Archive,
  ArchiveRestore,
  ArrowLeft,
  Check,
  ExternalLink,
  Heart,
  Loader2,
  Mail,
  MailOpen,
  Settings,
  Trash2,
  X,
} from "lucide-react"

import { RichText } from "@/components/shared/rich-text"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { ApiError } from "@/lib/api-client"
import { formatDateTime } from "@/lib/utils"
import {
  deleteContribution,
  deleteOwnDiary,
  listOwnerContributions,
  readOwnDiary,
  setContributionFlags,
  updateOwnDiary,
} from "@/services/diary-owner"
import type { ContributionPublic, DiaryPublic, Privacy } from "@/types/diary"
import { relationshipLabels, type Relationship } from "@/types/public"

const relationships = Object.entries(relationshipLabels) as [Relationship, string][]

export function OwnerDiaryPage() {
  const { diaryId = "" } = useParams()
  const navigate = useNavigate()

  const [diary, setDiary] = useState<DiaryPublic | null>(null)
  const [entries, setEntries] = useState<ContributionPublic[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [busyId, setBusyId] = useState<string | null>(null)

  const [q, setQ] = useState("")
  const [relationship, setRelationship] = useState("")
  const [anonymousOnly, setAnonymousOnly] = useState(false)
  const [favouritesOnly, setFavouritesOnly] = useState(false)
  const [unreadOnly, setUnreadOnly] = useState(false)
  const [pendingOnly, setPendingOnly] = useState(false)
  const [archived, setArchived] = useState<"all" | "only" | "without">("without")

  const [title, setTitle] = useState("")
  const [description, setDescription] = useState("")
  const [privacy, setPrivacy] = useState<Privacy>("private")
  const [deleting, setDeleting] = useState(false)
  const [allowAnonymous, setAllowAnonymous] = useState(true)
  const [showPublic, setShowPublic] = useState(false)
  const [moderation, setModeration] = useState(false)
  const [password, setPassword] = useState("")
  const [savingSettings, setSavingSettings] = useState(false)

  const loadEntries = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const response = await listOwnerContributions(diaryId, {
        q: q.trim() || undefined,
        relationship: relationship || undefined,
        anonymousOnly,
        favouritesOnly,
        unreadOnly,
        pendingOnly,
        archived: archived === "all" ? null : archived === "only",
      })
      setEntries(response.data)
      setTotal(response.meta.total)
    } catch (caught) {
      if (caught instanceof ApiError && caught.status === 404) {
        setError("This diary does not exist, or it is not yours.")
      } else {
        setError(caught instanceof Error ? caught.message : "Could not load entries.")
      }
    } finally {
      setLoading(false)
    }
  }, [
    diaryId,
    q,
    relationship,
    anonymousOnly,
    favouritesOnly,
    unreadOnly,
    pendingOnly,
    archived,
  ])

  useEffect(() => {
    let active = true
    readOwnDiary(diaryId)
      .then((found) => {
        if (!active) return
        setDiary(found)
        setTitle(found.title)
        setDescription(found.description ?? "")
        setPrivacy(found.privacy)
        setAllowAnonymous(found.allow_anonymous)
        setShowPublic(found.show_entries_publicly)
        setModeration(found.moderation_enabled)
      })
      .catch((caught) => {
        if (!active) return
        setError(
          caught instanceof ApiError && caught.status === 404
            ? "This diary does not exist, or it is not yours."
            : caught instanceof Error
              ? caught.message
              : "Could not open the diary.",
        )
        setLoading(false)
      })
    return () => {
      active = false
    }
  }, [diaryId])

  useEffect(() => {
    void loadEntries()
  }, [loadEntries])

  async function act(entry: ContributionPublic, flags: Record<string, boolean>) {
    setBusyId(entry.id)
    setNotice(null)
    try {
      await setContributionFlags(diaryId, entry.id, flags)
      await loadEntries()
    } catch (caught) {
      setNotice(caught instanceof Error ? caught.message : "Could not update the entry.")
    } finally {
      setBusyId(null)
    }
  }

  async function remove(entry: ContributionPublic) {
    setBusyId(entry.id)
    setNotice(null)
    try {
      await deleteContribution(diaryId, entry.id)
      await loadEntries()
      setNotice("The entry was removed.")
    } catch (caught) {
      setNotice(caught instanceof Error ? caught.message : "Could not remove the entry.")
    } finally {
      setBusyId(null)
    }
  }

  async function saveSettings(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSavingSettings(true)
    setNotice(null)
    try {
      const payload: Parameters<typeof updateOwnDiary>[1] = {
        title: title.trim(),
        description: description.trim() || null,
        privacy,
        allow_anonymous: allowAnonymous,
        show_entries_publicly: showPublic,
        moderation_enabled: moderation,
      }
      if (password) payload.password = password
      const updated = await updateOwnDiary(diaryId, payload)
      setDiary(updated)
      setPassword("")
      setNotice("Your book settings are saved.")
    } catch (caught) {
      setNotice(caught instanceof Error ? caught.message : "Could not save the settings.")
    } finally {
      setSavingSettings(false)
    }
  }

  async function removeDiary() {
    if (!window.confirm("Delete this diary and every entry in it? This cannot be undone.")) {
      return
    }
    setDeleting(true)
    try {
      await deleteOwnDiary(diaryId)
      navigate("/account", { replace: true })
    } catch (caught) {
      setNotice(caught instanceof Error ? caught.message : "Could not delete the diary.")
      setDeleting(false)
    }
  }

  async function removePassword() {
    setSavingSettings(true)
    try {
      const updated = await updateOwnDiary(diaryId, { password: "" })
      setDiary(updated)
      setNotice("The book password is removed.")
    } catch (caught) {
      setNotice(caught instanceof Error ? caught.message : "Could not remove the password.")
    } finally {
      setSavingSettings(false)
    }
  }

  if (error && !diary) {
    return (
      <div className="container flex max-w-md flex-col items-center py-24 text-center">
        <h1 className="text-3xl font-light">This page is not open.</h1>
        <p className="mt-3 text-sm text-brown-muted" role="alert">
          {error}
        </p>
        <Button asChild variant="outline" className="mt-7">
          <Link to="/account">Back to your diaries</Link>
        </Button>
      </div>
    )
  }

  if (!diary) {
    return (
      <div className="container flex min-h-[40vh] items-center justify-center">
        <p className="flex items-center gap-2 text-sm text-brown-soft" role="status">
          <Loader2 className="size-4 animate-spin" aria-hidden="true" />
          Gathering the pages…
        </p>
      </div>
    )
  }

  return (
    <div className="container max-w-4xl py-12">
      <Link
        to="/account"
        className="inline-flex items-center gap-1.5 text-sm text-brown-muted underline-offset-4 hover:underline"
      >
        <ArrowLeft className="size-3.5" aria-hidden="true" />
        All diaries
      </Link>

      <header className="mt-5 flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="eyebrow">Owner dashboard</p>
          <h1 className="mt-2 font-serif text-4xl font-light">{diary.title}</h1>
          <p className="mt-2 text-sm text-brown-muted">
            {total} {total === 1 ? "entry" : "entries"} · {diary.requires_password ? "Password" : "No password"} ·{" "}
            {diary.moderation_enabled ? "Review first" : "Publish at once"}
          </p>
        </div>
        <Button asChild variant="outline" size="sm">
          <Link to={`/book/${diary.slug}`}>
            <ExternalLink className="size-3.5" aria-hidden="true" />
            Open the public page
          </Link>
        </Button>
      </header>

      {notice && (
        <p className="mt-4 text-sm text-brown-muted" role="status">
          {notice}
        </p>
      )}

      <Card className="mt-7">
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-xl">
            <Settings className="size-4 text-rose-dark" aria-hidden="true" />
            Book settings
          </CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={saveSettings} className="space-y-4" noValidate>
            <div className="grid gap-4 sm:grid-cols-[1.5fr_1fr]">
              <div className="space-y-1.5">
                <label htmlFor="book-title" className="text-sm font-medium text-brown">
                  Title
                </label>
                <Input
                  id="book-title"
                  value={title}
                  maxLength={120}
                  onChange={(event) => setTitle(event.target.value)}
                />
              </div>
              <div className="space-y-1.5">
                <label htmlFor="book-privacy" className="text-sm font-medium text-brown">
                  Who can open it by link
                </label>
                <select
                  id="book-privacy"
                  value={privacy}
                  onChange={(event) => setPrivacy(event.target.value as Privacy)}
                  className="h-10 w-full rounded-md border border-input bg-ivory-50 px-3 text-sm text-brown"
                >
                  <option value="private">Private — only me</option>
                  <option value="unlisted">Shared by link</option>
                  <option value="public">Public</option>
                </select>
              </div>
            </div>

            <div className="space-y-1.5">
              <label htmlFor="book-description" className="text-sm font-medium text-brown">
                Introduction
              </label>
              <textarea
                id="book-description"
                value={description}
                maxLength={1000}
                rows={3}
                onChange={(event) => setDescription(event.target.value)}
                className="w-full rounded-md border border-input bg-ivory-50 px-3 py-2 text-sm leading-relaxed text-brown"
                placeholder="A welcome for the people who write here"
              />
            </div>

            <div className="grid gap-3 sm:grid-cols-3">
              <label className="flex items-start gap-2 rounded-md border border-beige/70 p-3 text-sm text-brown-muted">
                <input
                  type="checkbox"
                  checked={allowAnonymous}
                  onChange={(event) => setAllowAnonymous(event.target.checked)}
                  className="mt-0.5 accent-rose"
                />
                Allow anonymous entries
              </label>
              <label className="flex items-start gap-2 rounded-md border border-beige/70 p-3 text-sm text-brown-muted">
                <input
                  type="checkbox"
                  checked={showPublic}
                  onChange={(event) => setShowPublic(event.target.checked)}
                  className="mt-0.5 accent-rose"
                />
                Show approved entries publicly
              </label>
              <label className="flex items-start gap-2 rounded-md border border-beige/70 p-3 text-sm text-brown-muted">
                <input
                  type="checkbox"
                  checked={moderation}
                  onChange={(event) => setModeration(event.target.checked)}
                  className="mt-0.5 accent-rose"
                />
                Review every entry first
              </label>
            </div>

            <div className="flex flex-wrap items-end gap-2">
              <div className="min-w-56 flex-1 space-y-1.5">
                <label htmlFor="book-password-setting" className="text-sm font-medium text-brown">
                  New book password (optional)
                </label>
                <Input
                  id="book-password-setting"
                  type="password"
                  value={password}
                  minLength={8}
                  autoComplete="new-password"
                  onChange={(event) => setPassword(event.target.value)}
                  placeholder="At least 8 characters"
                />
              </div>
              <Button type="submit" variant="rose" disabled={savingSettings}>
                {savingSettings ? "Saving…" : "Save settings"}
              </Button>
              {diary.requires_password && (
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => void removePassword()}
                  disabled={savingSettings}
                >
                  Remove password
                </Button>
              )}
            </div>

            <div className="border-t border-beige/70 pt-4">
              <Button
                type="button"
                variant="ghost"
                onClick={() => void removeDiary()}
                disabled={deleting}
              >
                <Trash2 className="size-3.5" aria-hidden="true" />
                {deleting ? "Deleting…" : "Delete this diary"}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      <section aria-labelledby="filters-heading" className="mt-9">
        <h2 id="filters-heading" className="font-serif text-2xl font-light">
          Entries
        </h2>
        <div className="mt-4 flex flex-wrap items-end gap-2">
          <div className="min-w-48 flex-1 space-y-1.5">
            <label htmlFor="entry-search" className="text-xs text-brown-soft">
              Search name or title
            </label>
            <Input
              id="entry-search"
              value={q}
              onChange={(event) => setQ(event.target.value)}
              placeholder="Search…"
            />
          </div>
          <div className="space-y-1.5">
            <label htmlFor="entry-relationship" className="text-xs text-brown-soft">
              Relationship
            </label>
            <select
              id="entry-relationship"
              value={relationship}
              onChange={(event) => setRelationship(event.target.value)}
              className="h-10 rounded-md border border-input bg-ivory-50 px-3 text-sm text-brown"
            >
              <option value="">All</option>
              {relationships.map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </div>
          <div className="space-y-1.5">
            <label htmlFor="entry-archive" className="text-xs text-brown-soft">
              Archive
            </label>
            <select
              id="entry-archive"
              value={archived}
              onChange={(event) =>
                setArchived(event.target.value as "all" | "only" | "without")
              }
              className="h-10 rounded-md border border-input bg-ivory-50 px-3 text-sm text-brown"
            >
              <option value="without">Active only</option>
              <option value="all">All</option>
              <option value="only">Archived only</option>
            </select>
          </div>
        </div>

        <div className="mt-3 flex flex-wrap gap-2">
          {[
            { label: "Anonymous", value: anonymousOnly, set: setAnonymousOnly },
            { label: "Favourites", value: favouritesOnly, set: setFavouritesOnly },
            { label: "Unread", value: unreadOnly, set: setUnreadOnly },
            { label: "Waiting for approval", value: pendingOnly, set: setPendingOnly },
          ].map((toggle) => (
            <button
              key={toggle.label}
              type="button"
              aria-pressed={toggle.value}
              onClick={() => toggle.set(!toggle.value)}
              className={`rounded-full border px-3 py-1.5 text-xs transition-colors ${
                toggle.value
                  ? "border-rose/50 bg-rose/15 text-rose-dark"
                  : "border-beige-dark/60 text-brown-muted hover:border-rose/40"
              }`}
            >
              {toggle.label}
            </button>
          ))}
        </div>

        {loading ? (
          <p className="mt-6 flex items-center gap-2 text-sm text-brown-soft" role="status">
            <Loader2 className="size-4 animate-spin" aria-hidden="true" />
            Reading the entries…
          </p>
        ) : entries.length === 0 ? (
          <p className="mt-6 text-sm text-brown-muted">
            No entries match these filters. Share the book link so friends can write.
          </p>
        ) : (
          <ul className="mt-6 space-y-4">
            {entries.map((entry) => (
              <li key={entry.id} className="paper-texture paper-edge rounded-lg p-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="font-serif text-lg text-brown-ink">
                      {entry.displayed_anonymously
                        ? "Anonymous"
                        : entry.author_name ?? "A friend"}
                    </p>
                    <p className="text-xs text-brown-soft">
                      {relationshipLabels[entry.relationship]} ·{" "}
                      {formatDateTime(entry.created_at)}
                    </p>
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {!entry.is_read && <Badge variant="rose">Unread</Badge>}
                    {entry.is_favourite && <Badge variant="outline">Favourite</Badge>}
                    {!entry.is_approved && <Badge variant="outline">Pending</Badge>}
                    {entry.is_archived && <Badge variant="outline">Archived</Badge>}
                    {entry.sealed && <Badge variant="rose">Sealed</Badge>}
                  </div>
                </div>

                {entry.sealed ? (
                  <p className="mt-3 text-sm text-brown-muted">
                    This letter is sealed until {formatDateTime(entry.unlock_at)}. Its
                    words stay hidden until then.
                  </p>
                ) : (
                  <>
                    {entry.title && (
                      <p className="mt-2 text-sm font-medium text-brown">{entry.title}</p>
                    )}
                    <RichText
                      text={entry.content ?? ""}
                      className="mt-3 space-y-2 text-sm leading-relaxed text-brown-muted"
                    />
                    {entry.signature && (
                      <p className="mt-3 text-sm text-brown-soft">{entry.signature}</p>
                    )}
                  </>
                )}

                <div className="mt-4 flex flex-wrap gap-2">
                  <Button
                    size="sm"
                    variant="outline"
                    disabled={busyId === entry.id}
                    onClick={() => void act(entry, { is_favourite: !entry.is_favourite })}
                  >
                    <Heart className="size-3.5" aria-hidden="true" />
                    {entry.is_favourite ? "Unfavourite" : "Favourite"}
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    disabled={busyId === entry.id}
                    onClick={() => void act(entry, { is_read: !entry.is_read })}
                  >
                    {entry.is_read ? (
                      <Mail className="size-3.5" aria-hidden="true" />
                    ) : (
                      <MailOpen className="size-3.5" aria-hidden="true" />
                    )}
                    {entry.is_read ? "Mark unread" : "Mark read"}
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    disabled={busyId === entry.id}
                    onClick={() => void act(entry, { is_archived: !entry.is_archived })}
                  >
                    {entry.is_archived ? (
                      <ArchiveRestore className="size-3.5" aria-hidden="true" />
                    ) : (
                      <Archive className="size-3.5" aria-hidden="true" />
                    )}
                    {entry.is_archived ? "Unarchive" : "Archive"}
                  </Button>
                  {!entry.is_approved && (
                    <Button
                      size="sm"
                      variant="rose"
                      disabled={busyId === entry.id}
                      onClick={() => void act(entry, { is_approved: true })}
                    >
                      <Check className="size-3.5" aria-hidden="true" />
                      Approve
                    </Button>
                  )}
                  {entry.is_approved && (
                    <Button
                      size="sm"
                      variant="outline"
                      disabled={busyId === entry.id}
                      onClick={() => void act(entry, { is_approved: false })}
                    >
                      <X className="size-3.5" aria-hidden="true" />
                      Reject
                    </Button>
                  )}
                  <Button
                    size="sm"
                    variant="ghost"
                    disabled={busyId === entry.id}
                    onClick={() => void remove(entry)}
                  >
                    <Trash2 className="size-3.5" aria-hidden="true" />
                    Delete
                  </Button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  )
}
