import { useCallback, useEffect, useState, type FormEvent } from "react"
import { Link } from "react-router-dom"
import { motion } from "framer-motion"
import { Bell, BookOpen, Hourglass, Loader2, Lock, Mail, Plus, Unlock } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { useAuth } from "@/context/auth-context"
import { createDiary, listDiaries } from "@/services/diaries"
import type { DiaryPublic, Privacy } from "@/types/diary"
import { formatDateTime } from "@/lib/utils"

const privacyLabel: Record<Privacy, string> = {
  private: "Private",
  unlisted: "Shared by link",
  public: "Public",
}

function DiaryRow({ diary }: { diary: DiaryPublic }) {
  return (
    <li className="paper-texture paper-edge flex flex-col gap-3 rounded-lg p-4 sm:flex-row sm:items-center sm:justify-between">
      <div>
        <p className="font-serif text-lg text-brown-ink">{diary.title}</p>
        <p className="mt-1 text-xs text-brown-soft">
          {diary.contribution_count} {diary.contribution_count === 1 ? "entry" : "entries"} ·{" "}
          {privacyLabel[diary.privacy]} · started {formatDateTime(diary.created_at)}
        </p>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <Badge variant={diary.privacy === "private" ? "default" : "rose"}>
          {diary.privacy === "private" ? (
            <Lock className="size-3" aria-hidden="true" />
          ) : (
            <Unlock className="size-3" aria-hidden="true" />
          )}
          {privacyLabel[diary.privacy]}
        </Badge>
        {diary.requires_password && <Badge variant="outline">Password</Badge>}
        <Button asChild size="sm" variant="outline">
          <Link to={`/account/diaries/${diary.id}`}>Manage entries</Link>
        </Button>
      </div>
    </li>
  )
}

export function AccountPage() {
  const { user } = useAuth()
  const [diaries, setDiaries] = useState<DiaryPublic[]>([])
  const [loading, setLoading] = useState(true)
  const [listError, setListError] = useState<string | null>(null)

  const [title, setTitle] = useState("")
  const [privacy, setPrivacy] = useState<Privacy>("private")
  const [creating, setCreating] = useState(false)
  const [formError, setFormError] = useState<string | null>(null)

  const loadDiaries = useCallback(async () => {
    setLoading(true)
    setListError(null)
    try {
      const response = await listDiaries(1, 20)
      setDiaries(response.data)
    } catch (error) {
      setListError(error instanceof Error ? error.message : "Could not load your diaries.")
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void loadDiaries()
  }, [loadDiaries])

  async function handleCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!title.trim()) {
      setFormError("Give your diary a title.")
      return
    }
    setFormError(null)
    setCreating(true)
    try {
      const created = await createDiary({ title: title.trim(), privacy })
      setDiaries((current) => [created, ...current])
      setTitle("")
      setPrivacy("private")
    } catch (error) {
      setFormError(error instanceof Error ? error.message : "Could not create the diary.")
    } finally {
      setCreating(false)
    }
  }

  return (
    <div className="container max-w-4xl py-14">
      <motion.header
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4 }}
      >
        <p className="eyebrow">Your pages</p>
        <h1 className="mt-2 text-4xl font-light">
          Hello, {user?.display_name ?? "friend"}.
        </h1>
        <p className="mt-3 flex flex-wrap items-center gap-2 text-sm text-brown-muted">
          {user?.email}
          {user?.is_verified ? (
            <Badge variant="success">Verified</Badge>
          ) : (
            <Badge variant="outline">Email not verified</Badge>
          )}
        </p>
      </motion.header>

      <div className="mt-6 flex flex-wrap gap-3">
        <Button asChild variant="outline" size="sm">
          <Link to="/capsules">
            <Hourglass className="size-3.5" aria-hidden="true" />
            Time capsules
          </Link>
        </Button>
        <Button asChild variant="outline" size="sm">
          <Link to="/letters">
            <Mail className="size-3.5" aria-hidden="true" />
            Future letters
          </Link>
        </Button>
        <Button asChild variant="outline" size="sm">
          <Link to="/notifications">
            <Bell className="size-3.5" aria-hidden="true" />
            Notifications
          </Link>
        </Button>
      </div>

      <div className="mt-8 grid gap-6 lg:grid-cols-[1.4fr_1fr]">
        <section aria-labelledby="diaries-heading">
          <h2 id="diaries-heading" className="flex items-center gap-2 font-serif text-2xl font-light">
            <BookOpen className="size-4 text-rose-dark" aria-hidden="true" />
            Your diaries
          </h2>

          {loading && (
            <p className="mt-6 flex items-center gap-2 text-sm text-brown-soft" role="status">
              <Loader2 className="size-4 animate-spin" aria-hidden="true" />
              Gathering your pages…
            </p>
          )}

          {listError && (
            <p className="mt-6 text-sm text-destructive" role="alert">
              {listError}
            </p>
          )}

          {!loading && !listError && diaries.length === 0 && (
            <Card className="mt-6">
              <CardContent className="p-6 text-sm leading-relaxed text-brown-muted">
                No diaries yet. Start one on the right. Then share its link with a
                friend and let them write the first entry.
              </CardContent>
            </Card>
          )}

          {diaries.length > 0 && (
            <ul className="mt-6 space-y-3">
              {diaries.map((diary) => (
                <DiaryRow key={diary.id} diary={diary} />
              ))}
            </ul>
          )}
        </section>

        <section aria-labelledby="new-diary-heading">
          <Card>
            <CardHeader>
              <CardTitle id="new-diary-heading" className="text-xl">
                Start a diary
              </CardTitle>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleCreate} className="space-y-4" noValidate>
                <div className="space-y-1.5">
                  <label htmlFor="diary-title" className="text-sm font-medium text-brown">
                    Title
                  </label>
                  <Input
                    id="diary-title"
                    value={title}
                    maxLength={120}
                    required
                    onChange={(event) => setTitle(event.target.value)}
                    placeholder="Summer of 2026"
                  />
                </div>

                <div className="space-y-1.5">
                  <label htmlFor="diary-privacy" className="text-sm font-medium text-brown">
                    Who can read it
                  </label>
                  <select
                    id="diary-privacy"
                    value={privacy}
                    onChange={(event) => setPrivacy(event.target.value as Privacy)}
                    className="h-10 w-full rounded-md border border-input bg-ivory-50 px-3 text-sm text-brown shadow-ink focus-visible:border-rose/60"
                  >
                    <option value="private">Private — only me</option>
                    <option value="unlisted">Shared by link — friends I invite</option>
                    <option value="public">Public — anyone with the link</option>
                  </select>
                </div>

                {formError && (
                  <p className="text-sm text-destructive" role="alert">
                    {formError}
                  </p>
                )}

                <Button type="submit" variant="rose" className="w-full" disabled={creating}>
                  <Plus className="size-4" aria-hidden="true" />
                  {creating ? "Binding the pages…" : "Create diary"}
                </Button>
              </form>
            </CardContent>
          </Card>
        </section>
      </div>
    </div>
  )
}
