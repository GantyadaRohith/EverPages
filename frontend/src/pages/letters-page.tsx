import { useCallback, useEffect, useState, type FormEvent } from "react"
import { Link } from "react-router-dom"
import { motion } from "framer-motion"
import { Loader2, Mail, PenLine, Send, Trash2 } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import {
  cancelLetter,
  createLetter,
  deleteLetter,
  listLetters,
} from "@/services/letters"
import { listDiaries } from "@/services/diaries"
import { formatDateTime } from "@/lib/utils"
import type { DiaryPublic } from "@/types/diary"
import type { LetterPublic, LetterStatus } from "@/types/letter"

const statusVariant: Record<
  LetterStatus,
  "default" | "rose" | "success" | "warning" | "outline"
> = {
  scheduled: "default",
  delivered: "success",
  cancelled: "outline",
  failed: "warning",
}

export function LettersPage() {
  const [letters, setLetters] = useState<LetterPublic[]>([])
  const [diaries, setDiaries] = useState<DiaryPublic[]>([])
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState<string | null>(null)

  const [recipient, setRecipient] = useState("")
  const [subject, setSubject] = useState("")
  const [body, setBody] = useState("")
  const [deliverAt, setDeliverAt] = useState("")
  const [diaryId, setDiaryId] = useState("")
  const [saving, setSaving] = useState(false)
  const [formError, setFormError] = useState<string | null>(null)

  const load = useCallback(async () => {
    setLoading(true)
    setLoadError(null)
    try {
      const [letterList, diaryList] = await Promise.all([
        listLetters(1, 20),
        listDiaries(1, 50),
      ])
      setLetters(letterList.data)
      setDiaries(diaryList.data)
    } catch (error) {
      setLoadError(error instanceof Error ? error.message : "Could not load letters.")
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void load()
  }, [load])

  async function handleCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!deliverAt) {
      setFormError("Choose the date when the letter should arrive.")
      return
    }
    setFormError(null)
    setSaving(true)
    try {
      const created = await createLetter({
        recipient_email: recipient.trim(),
        subject: subject.trim(),
        body: body.trim(),
        deliver_at: new Date(deliverAt).toISOString(),
        ...(diaryId ? { diary_id: diaryId } : {}),
      })
      setLetters((current) => [created, ...current])
      setRecipient("")
      setSubject("")
      setBody("")
      setDeliverAt("")
      setDiaryId("")
    } catch (error) {
      setFormError(error instanceof Error ? error.message : "Could not save the letter.")
    } finally {
      setSaving(false)
    }
  }

  async function handleDelete(letter: LetterPublic) {
    if (!window.confirm("Delete this letter?")) return
    try {
      await deleteLetter(letter.id)
      setLetters((current) => current.filter((item) => item.id !== letter.id))
    } catch (error) {
      setLoadError(error instanceof Error ? error.message : "Could not delete the letter.")
    }
  }

  async function handleCancel(letter: LetterPublic) {
    try {
      const updated = await cancelLetter(letter.id)
      setLetters((current) =>
        current.map((item) => (item.id === letter.id ? updated : item)),
      )
    } catch (error) {
      setLoadError(error instanceof Error ? error.message : "Could not cancel the letter.")
    }
  }

  return (
    <div className="container max-w-4xl py-14">
      <motion.header initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}>
        <p className="eyebrow">Keepsakes</p>
        <h1 className="mt-2 text-4xl font-light">Future letters</h1>
        <p className="mt-3 max-w-xl text-sm leading-relaxed text-brown-muted">
          Write to someone you love and choose the day it arrives. You can cancel
          a letter until it is sent.
        </p>
      </motion.header>

      <div className="mt-10 grid gap-6 lg:grid-cols-[1.4fr_1fr]">
        <section aria-labelledby="letters-heading">
          <h2 id="letters-heading" className="flex items-center gap-2 font-serif text-2xl font-light">
            <Mail className="size-4 text-rose-dark" aria-hidden="true" />
            Your letters
          </h2>

          {loading && (
            <p className="mt-6 flex items-center gap-2 text-sm text-brown-soft" role="status">
              <Loader2 className="size-4 animate-spin" aria-hidden="true" />
              Counting the days…
            </p>
          )}
          {loadError && (
            <p className="mt-6 text-sm text-destructive" role="alert">
              {loadError}
            </p>
          )}

          {!loading && letters.length === 0 && (
            <Card className="mt-6">
              <CardContent className="p-6 text-sm text-brown-muted">
                No letters yet. Some words are better kept for a later season.
              </CardContent>
            </Card>
          )}

          <ul className="mt-6 space-y-3">
            {letters.map((letter) => (
              <li key={letter.id} className="paper-texture paper-edge rounded-lg p-5">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <p className="font-serif text-lg text-brown-ink">{letter.subject}</p>
                    <p className="mt-1 text-xs text-brown-soft">
                      To {letter.recipient_email} · arrives {formatDateTime(letter.deliver_at)}
                    </p>
                  </div>
                  <Badge variant={statusVariant[letter.status]}>
                    {letter.status === "scheduled" ? "Scheduled" : letter.status}
                  </Badge>
                </div>

                {letter.status !== "delivered" && (
                  <div className="mt-4 flex flex-wrap justify-end gap-2">
                    {letter.status === "scheduled" && (
                      <Button size="sm" variant="ghost" onClick={() => void handleCancel(letter)}>
                        Cancel letter
                      </Button>
                    )}
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => void handleDelete(letter)}
                      aria-label={`Delete ${letter.subject}`}
                    >
                      <Trash2 className="size-3.5" aria-hidden="true" />
                      Delete
                    </Button>
                  </div>
                )}
              </li>
            ))}
          </ul>
        </section>

        <section aria-labelledby="new-letter-heading">
          <Card>
            <CardHeader>
              <CardTitle id="new-letter-heading" className="flex items-center gap-2 text-xl">
                <PenLine className="size-4 text-rose-dark" aria-hidden="true" />
                Write a letter
              </CardTitle>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleCreate} className="space-y-4" noValidate>
                <div className="space-y-1.5">
                  <label htmlFor="letter-recipient" className="text-sm font-medium text-brown">
                    Recipient email
                  </label>
                  <Input
                    id="letter-recipient"
                    type="email"
                    value={recipient}
                    required
                    onChange={(event) => setRecipient(event.target.value)}
                    placeholder="friend@example.com"
                  />
                </div>

                <div className="space-y-1.5">
                  <label htmlFor="letter-subject" className="text-sm font-medium text-brown">
                    Subject
                  </label>
                  <Input
                    id="letter-subject"
                    value={subject}
                    required
                    maxLength={160}
                    onChange={(event) => setSubject(event.target.value)}
                    placeholder="When the winter comes"
                  />
                </div>

                <div className="space-y-1.5">
                  <label htmlFor="letter-body" className="text-sm font-medium text-brown">
                    Your letter
                  </label>
                  <textarea
                    id="letter-body"
                    value={body}
                    required
                    rows={4}
                    maxLength={20000}
                    onChange={(event) => setBody(event.target.value)}
                    className="w-full rounded-md border border-input bg-ivory-50 px-3 py-2 text-sm leading-relaxed text-brown shadow-ink placeholder:text-brown-soft/70 focus-visible:border-rose/60"
                    placeholder="Write the words you want them to read later…"
                  />
                </div>

                <div className="space-y-1.5">
                  <label htmlFor="letter-date" className="text-sm font-medium text-brown">
                    Deliver on
                  </label>
                  <Input
                    id="letter-date"
                    type="datetime-local"
                    value={deliverAt}
                    required
                    onChange={(event) => setDeliverAt(event.target.value)}
                  />
                </div>

                <div className="space-y-1.5">
                  <label htmlFor="letter-diary" className="text-sm font-medium text-brown">
                    Link to a diary (optional)
                  </label>
                  <select
                    id="letter-diary"
                    value={diaryId}
                    onChange={(event) => setDiaryId(event.target.value)}
                    className="h-10 w-full rounded-md border border-input bg-ivory-50 px-3 text-sm text-brown shadow-ink focus-visible:border-rose/60"
                  >
                    <option value="">No diary</option>
                    {diaries.map((diary) => (
                      <option key={diary.id} value={diary.id}>
                        {diary.title}
                      </option>
                    ))}
                  </select>
                </div>

                {formError && (
                  <p className="text-sm text-destructive" role="alert">
                    {formError}
                  </p>
                )}

                <Button type="submit" variant="rose" className="w-full" disabled={saving}>
                  <Send className="size-4" aria-hidden="true" />
                  {saving ? "Sealing the letter…" : "Schedule letter"}
                </Button>

                <p className="text-xs leading-relaxed text-brown-soft">
                  Email delivery needs an SMTP connection on the server. Until it
                  is set, letters stay scheduled.{" "}
                  <Link to="/connection" className="underline-offset-4 hover:underline">
                    Check the server
                  </Link>
                  .
                </p>
              </form>
            </CardContent>
          </Card>
        </section>
      </div>
    </div>
  )
}
