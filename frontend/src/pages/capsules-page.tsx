import { useCallback, useEffect, useState, type FormEvent } from "react"
import { Link } from "react-router-dom"
import { motion } from "framer-motion"
import { Hourglass, Loader2, Lock, LockOpen, Plus, Trash2 } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import {
  createCapsule,
  deleteCapsule,
  listCapsules,
  readCapsule,
} from "@/services/capsules"
import { listDiaries } from "@/services/diaries"
import { formatDateTime } from "@/lib/utils"
import type { CapsulePublic } from "@/types/capsule"
import type { DiaryPublic } from "@/types/diary"

export function CapsulesPage() {
  const [capsules, setCapsules] = useState<CapsulePublic[]>([])
  const [diaries, setDiaries] = useState<DiaryPublic[]>([])
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [opened, setOpened] = useState<Record<string, string>>({})
  const [opening, setOpening] = useState<string | null>(null)
  const [removing, setRemoving] = useState<string | null>(null)

  const [diaryId, setDiaryId] = useState("")
  const [title, setTitle] = useState("")
  const [content, setContent] = useState("")
  const [unlockAt, setUnlockAt] = useState("")
  const [saving, setSaving] = useState(false)
  const [formError, setFormError] = useState<string | null>(null)

  const load = useCallback(async () => {
    setLoading(true)
    setLoadError(null)
    try {
      const [capsuleList, diaryList] = await Promise.all([
        listCapsules(1, 20),
        listDiaries(1, 50),
      ])
      setCapsules(capsuleList.data)
      setDiaries(diaryList.data)
      setDiaryId((current) => current || diaryList.data[0]?.id || "")
    } catch (error) {
      setLoadError(error instanceof Error ? error.message : "Could not load capsules.")
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void load()
  }, [load])

  async function handleOpen(capsule: CapsulePublic) {
    setOpening(capsule.id)
    try {
      const fresh = await readCapsule(capsule.id)
      if (fresh.content) {
        setOpened((current) => ({ ...current, [capsule.id]: fresh.content as string }))
      }
      setCapsules((current) =>
        current.map((item) =>
          item.id === capsule.id
            ? { ...item, is_locked: fresh.is_locked, content: fresh.content }
            : item,
        ),
      )
    } catch (error) {
      setLoadError(error instanceof Error ? error.message : "Could not open the capsule.")
    } finally {
      setOpening(null)
    }
  }

  async function handleDelete(capsule: CapsulePublic) {
    if (!window.confirm("Delete this capsule and its words?")) return
    setRemoving(capsule.id)
    try {
      await deleteCapsule(capsule.id)
      setCapsules((current) => current.filter((item) => item.id !== capsule.id))
    } catch (error) {
      setLoadError(error instanceof Error ? error.message : "Could not delete the capsule.")
    } finally {
      setRemoving(null)
    }
  }

  async function handleCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!diaryId) {
      setFormError("Create a diary first, then seal a capsule inside it.")
      return
    }
    if (!unlockAt) {
      setFormError("Choose the date when the capsule should open.")
      return
    }
    setFormError(null)
    setSaving(true)
    try {
      const created = await createCapsule({
        diary_id: diaryId,
        title: title.trim(),
        content: content.trim(),
        unlock_at: new Date(unlockAt).toISOString(),
      })
      setCapsules((current) => [created, ...current])
      setTitle("")
      setContent("")
      setUnlockAt("")
    } catch (error) {
      setFormError(error instanceof Error ? error.message : "Could not seal the capsule.")
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="container max-w-4xl py-14">
      <motion.header initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}>
        <p className="eyebrow">Keepsakes</p>
        <h1 className="mt-2 text-4xl font-light">Time capsules</h1>
        <p className="mt-3 max-w-xl text-sm leading-relaxed text-brown-muted">
          Seal a note and choose when it should open. The words stay hidden
          until that day.
        </p>
      </motion.header>

      <div className="mt-10 grid gap-6 lg:grid-cols-[1.4fr_1fr]">
        <section aria-labelledby="capsules-heading">
          <h2 id="capsules-heading" className="flex items-center gap-2 font-serif text-2xl font-light">
            <Hourglass className="size-4 text-rose-dark" aria-hidden="true" />
            Your capsules
          </h2>

          {loading && (
            <p className="mt-6 flex items-center gap-2 text-sm text-brown-soft" role="status">
              <Loader2 className="size-4 animate-spin" aria-hidden="true" />
              Checking the seals…
            </p>
          )}
          {loadError && (
            <p className="mt-6 text-sm text-destructive" role="alert">
              {loadError}
            </p>
          )}

          {!loading && capsules.length === 0 && (
            <Card className="mt-6">
              <CardContent className="p-6 text-sm text-brown-muted">
                Nothing sealed yet. A capsule is a good place for words that
                need time before they are read.
              </CardContent>
            </Card>
          )}

          <ul className="mt-6 space-y-3">
            {capsules.map((capsule) => {
              const revealed = opened[capsule.id] ?? capsule.content
              return (
                <li key={capsule.id} className="paper-texture paper-edge rounded-lg p-5">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <p className="font-serif text-lg text-brown-ink">{capsule.title}</p>
                      <p className="mt-1 text-xs text-brown-soft">
                        Opens {formatDateTime(capsule.unlock_at)}
                      </p>
                    </div>
                    <Badge variant={capsule.is_locked ? "default" : "rose"}>
                      {capsule.is_locked ? (
                        <Lock className="size-3" aria-hidden="true" />
                      ) : (
                        <LockOpen className="size-3" aria-hidden="true" />
                      )}
                      {capsule.is_locked ? "Sealed" : "Open"}
                    </Badge>
                  </div>

                  {revealed ? (
                    <p className="mt-4 whitespace-pre-line text-sm leading-relaxed text-brown-muted">
                      {revealed}
                    </p>
                  ) : (
                    <div className="mt-4 flex items-center justify-between gap-3">
                      <p className="text-sm italic text-brown-soft">
                        The words are resting until the unlock date.
                      </p>
                      <Button
                        size="sm"
                        variant="outline"
                        disabled={capsule.is_locked || opening === capsule.id}
                        onClick={() => void handleOpen(capsule)}
                      >
                        {capsule.is_locked
                          ? "Still sealed"
                          : opening === capsule.id
                            ? "Opening…"
                            : "Open capsule"}
                      </Button>
                    </div>
                  )}

                  <div className="mt-3 flex justify-end">
                    <Button
                      size="sm"
                      variant="ghost"
                      disabled={removing === capsule.id}
                      onClick={() => void handleDelete(capsule)}
                      aria-label={`Delete ${capsule.title}`}
                    >
                      <Trash2 className="size-3.5" aria-hidden="true" />
                      Delete
                    </Button>
                  </div>
                </li>
              )
            })}
          </ul>
        </section>

        <section aria-labelledby="new-capsule-heading">
          <Card>
            <CardHeader>
              <CardTitle id="new-capsule-heading" className="text-xl">
                Seal a note
              </CardTitle>
            </CardHeader>
            <CardContent>
              {diaries.length === 0 && !loading ? (
                <p className="text-sm leading-relaxed text-brown-muted">
                  A capsule lives inside a diary.{" "}
                  <Link to="/account" className="text-rose-dark underline-offset-4 hover:underline">
                    Create a diary first
                  </Link>
                  .
                </p>
              ) : (
                <form onSubmit={handleCreate} className="space-y-4" noValidate>
                  <div className="space-y-1.5">
                    <label htmlFor="capsule-diary" className="text-sm font-medium text-brown">
                      Diary
                    </label>
                    <select
                      id="capsule-diary"
                      value={diaryId}
                      onChange={(event) => setDiaryId(event.target.value)}
                      className="h-10 w-full rounded-md border border-input bg-ivory-50 px-3 text-sm text-brown shadow-ink focus-visible:border-rose/60"
                    >
                      {diaries.map((diary) => (
                        <option key={diary.id} value={diary.id}>
                          {diary.title}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="space-y-1.5">
                    <label htmlFor="capsule-title" className="text-sm font-medium text-brown">
                      Title
                    </label>
                    <Input
                      id="capsule-title"
                      value={title}
                      required
                      maxLength={120}
                      onChange={(event) => setTitle(event.target.value)}
                      placeholder="Open when you miss home"
                    />
                  </div>

                  <div className="space-y-1.5">
                    <label htmlFor="capsule-content" className="text-sm font-medium text-brown">
                      Sealed words
                    </label>
                    <textarea
                      id="capsule-content"
                      value={content}
                      required
                      rows={4}
                      maxLength={20000}
                      onChange={(event) => setContent(event.target.value)}
                      className="w-full rounded-md border border-input bg-ivory-50 px-3 py-2 text-sm leading-relaxed text-brown shadow-ink placeholder:text-brown-soft/70 focus-visible:border-rose/60"
                      placeholder="A message for a later you…"
                    />
                  </div>

                  <div className="space-y-1.5">
                    <label htmlFor="capsule-unlock" className="text-sm font-medium text-brown">
                      Open on
                    </label>
                    <Input
                      id="capsule-unlock"
                      type="datetime-local"
                      value={unlockAt}
                      required
                      onChange={(event) => setUnlockAt(event.target.value)}
                    />
                  </div>

                  {formError && (
                    <p className="text-sm text-destructive" role="alert">
                      {formError}
                    </p>
                  )}

                  <Button type="submit" variant="rose" className="w-full" disabled={saving}>
                    <Plus className="size-4" aria-hidden="true" />
                    {saving ? "Sealing…" : "Seal capsule"}
                  </Button>
                </form>
              )}
            </CardContent>
          </Card>
        </section>
      </div>
    </div>
  )
}
