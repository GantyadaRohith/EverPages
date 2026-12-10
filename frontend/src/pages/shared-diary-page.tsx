import { useCallback, useEffect, useState, type FormEvent } from "react"
import { Link, useLocation, useParams } from "react-router-dom"
import { motion } from "framer-motion"
import { Feather, Loader2, Lock, Unlock } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { useAuth } from "@/context/auth-context"
import {
  createContribution,
  listContributions,
  readSharedDiary,
} from "@/services/diaries"
import { ApiError } from "@/lib/api-client"
import { formatDateTime } from "@/lib/utils"
import type { ContributionPublic, DiaryPublic, EntryType } from "@/types/diary"

const entryLabels: Record<EntryType, string> = {
  note: "Note",
  memory: "Memory",
  compliment: "Compliment",
  wish: "Wish",
}

type PageState = "loading" | "ready" | "missing" | "error"

function EntryCard({ entry }: { entry: ContributionPublic }) {
  return (
    <motion.li
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      className="paper-texture paper-edge rounded-lg p-5"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="font-serif text-lg text-brown-ink">{entry.author_name}</p>
        <Badge variant="rose">{entryLabels[entry.entry_type]}</Badge>
      </div>
      {entry.title && <p className="mt-1 text-sm font-medium text-brown">{entry.title}</p>}
      <p className="mt-3 whitespace-pre-line text-sm leading-relaxed text-brown-muted">
        {entry.content}
      </p>
      <p className="mt-3 text-xs text-brown-soft">{formatDateTime(entry.created_at)}</p>
    </motion.li>
  )
}

export function SharedDiaryPage() {
  const { slug = "" } = useParams()
  const location = useLocation()
  const { status, user } = useAuth()

  const [state, setState] = useState<PageState>("loading")
  const [diary, setDiary] = useState<DiaryPublic | null>(null)
  const [entries, setEntries] = useState<ContributionPublic[]>([])
  const [loadError, setLoadError] = useState<string | null>(null)

  const [content, setContent] = useState("")
  const [authorName, setAuthorName] = useState("")
  const [entryType, setEntryType] = useState<EntryType>("memory")
  const [saving, setSaving] = useState(false)
  const [formError, setFormError] = useState<string | null>(null)

  const load = useCallback(async () => {
    if (status !== "authenticated") {
      setState(status === "loading" ? "loading" : "missing")
      return
    }
    setState("loading")
    setLoadError(null)
    try {
      const found = await readSharedDiary(slug)
      const list = await listContributions(found.id, 1, 50)
      setDiary(found)
      setEntries(list.data)
      setState("ready")
    } catch (error) {
      if (error instanceof ApiError && error.status === 404) {
        setState("missing")
        return
      }
      setLoadError(error instanceof Error ? error.message : "Could not open this diary.")
      setState("error")
    }
  }, [slug, status])

  useEffect(() => {
    void load()
  }, [load])

  const isOwner = Boolean(user && diary && diary.owner_id === user.id)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!diary) return
    if (!content.trim()) {
      setFormError("Write a few words before you send them.")
      return
    }
    setFormError(null)
    setSaving(true)
    try {
      const created = await createContribution(diary.id, {
        content: content.trim(),
        entry_type: entryType,
        author_name: authorName.trim() || undefined,
      })
      setEntries((current) => [created, ...current])
      setContent("")
      setFormError(null)
    } catch (error) {
      setFormError(error instanceof Error ? error.message : "Could not save your entry.")
    } finally {
      setSaving(false)
    }
  }

  if (status === "anonymous") {
    return (
      <div className="container flex max-w-md flex-col items-center py-24 text-center">
        <span className="inline-flex size-10 items-center justify-center rounded-full border border-rose/25 bg-rose/10 text-rose-dark">
          <Lock className="size-4" aria-hidden="true" />
        </span>
        <h1 className="mt-4 text-3xl font-light">This page is shared with friends.</h1>
        <p className="mt-3 text-sm leading-relaxed text-brown-muted">
          Sign in or create an account to read this diary and leave a few words.
        </p>
        <Button asChild className="mt-7">
          <Link to="/login" state={{ from: location.pathname }}>
            Sign in to continue
          </Link>
        </Button>
      </div>
    )
  }

  if (state === "missing") {
    return (
      <div className="container flex max-w-md flex-col items-center py-24 text-center">
        <h1 className="text-3xl font-light">This page is not open.</h1>
        <p className="mt-3 text-sm leading-relaxed text-brown-muted">
          The diary does not exist, is private, or the owner closed it.
        </p>
        <Button asChild variant="outline" className="mt-7">
          <Link to="/">Return home</Link>
        </Button>
      </div>
    )
  }

  if (state === "loading" || state === "error") {
    return (
      <div className="container flex min-h-[40vh] items-center justify-center">
        {state === "loading" ? (
          <p className="flex items-center gap-2 text-sm text-brown-soft" role="status">
            <Loader2 className="size-4 animate-spin" aria-hidden="true" />
            Opening the diary…
          </p>
        ) : (
          <p className="text-sm text-destructive" role="alert">
            {loadError}
          </p>
        )}
      </div>
    )
  }

  return (
    <div className="container max-w-3xl py-14">
      <motion.header
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4 }}
        className="text-center"
      >
        <Badge variant="outline">
          {diary?.privacy === "public" ? (
            <Unlock className="size-3" aria-hidden="true" />
          ) : (
            <Lock className="size-3" aria-hidden="true" />
          )}
          {diary?.privacy === "public" ? "Public diary" : "Shared by link"}
        </Badge>
        <h1 className="mt-4 text-balance text-4xl font-light">{diary?.title}</h1>
        {diary?.description && (
          <p className="mt-3 text-sm leading-relaxed text-brown-muted">{diary.description}</p>
        )}
        <p className="mt-3 text-xs text-brown-soft">
          {diary?.contribution_count} {diary?.contribution_count === 1 ? "entry" : "entries"} ·{" "}
          started {formatDateTime(diary?.created_at)}
        </p>
      </motion.header>

      {isOwner ? (
        <Card className="mt-8">
          <CardContent className="p-5 text-sm text-brown-muted">
            This is your diary. <Link to="/account" className="text-rose-dark underline-offset-4 hover:underline">Open your account</Link>{" "}
            to change its privacy or hide entries.
          </CardContent>
        </Card>
      ) : (
        <Card className="mt-8">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-xl">
              <Feather className="size-4 text-rose-dark" aria-hidden="true" />
              Leave a few words
            </CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="space-y-4" noValidate>
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <label htmlFor="author-name" className="text-sm font-medium text-brown">
                    Signed as
                  </label>
                  <Input
                    id="author-name"
                    value={authorName}
                    maxLength={60}
                    onChange={(event) => setAuthorName(event.target.value)}
                    placeholder={user?.display_name ?? "Your name"}
                  />
                </div>
                <div className="space-y-1.5">
                  <label htmlFor="entry-type" className="text-sm font-medium text-brown">
                    Kind of entry
                  </label>
                  <select
                    id="entry-type"
                    value={entryType}
                    onChange={(event) => setEntryType(event.target.value as EntryType)}
                    className="h-10 w-full rounded-md border border-input bg-ivory-50 px-3 text-sm text-brown shadow-ink focus-visible:border-rose/60"
                  >
                    <option value="memory">Memory</option>
                    <option value="note">Note</option>
                    <option value="compliment">Compliment</option>
                    <option value="wish">Wish</option>
                  </select>
                </div>
              </div>

              <div className="space-y-1.5">
                <label htmlFor="entry-content" className="text-sm font-medium text-brown">
                  Your words
                </label>
                <textarea
                  id="entry-content"
                  value={content}
                  required
                  maxLength={10000}
                  rows={5}
                  onChange={(event) => setContent(event.target.value)}
                  placeholder="A memory, a thank you, a wish for the future…"
                  className="w-full rounded-md border border-input bg-ivory-50 px-3 py-2 text-sm leading-relaxed text-brown shadow-ink placeholder:text-brown-soft/70 focus-visible:border-rose/60"
                />
              </div>

              {formError && (
                <p className="text-sm text-destructive" role="alert">
                  {formError}
                </p>
              )}

              <Button type="submit" variant="rose" disabled={saving}>
                {saving ? "Keeping your words…" : "Add entry"}
              </Button>
            </form>
          </CardContent>
        </Card>
      )}

      <section aria-labelledby="entries-heading" className="mt-10">
        <h2 id="entries-heading" className="font-serif text-2xl font-light">
          Entries
        </h2>
        {entries.length === 0 ? (
          <p className="mt-4 text-sm text-brown-muted">
            No entries yet. You could write the first one.
          </p>
        ) : (
          <ul className="mt-4 space-y-4">
            {entries.map((entry) => (
              <EntryCard key={entry.id} entry={entry} />
            ))}
          </ul>
        )}
      </section>
    </div>
  )
}
