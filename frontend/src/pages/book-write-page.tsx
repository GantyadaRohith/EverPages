import { useCallback, useEffect, useMemo, useRef, useState, type FormEvent } from "react"
import { Link, useNavigate, useParams } from "react-router-dom"
import { ArrowLeft, Bold, Eye, Feather, Italic, Loader2, Lock, Send } from "lucide-react"

import { PasswordGate } from "@/components/public/password-gate"
import { RichText } from "@/components/shared/rich-text"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { ApiError } from "@/lib/api-client"
import { getPublicDiary, submitPublicContribution } from "@/services/public"
import { relationshipLabels, type PublicDiaryInfo, type Relationship } from "@/types/public"

const MAX_CONTENT = 5000

const prompts = [
  "The first thing I remember about you is…",
  "You always made me laugh when…",
  "A small moment with you I never forgot…",
  "Thank you for…",
  "You are better than you think at…",
  "I hope you always remember…",
  "One day I want us to…",
  "The thing I miss most is…",
  "If I could tell you one thing, it would be…",
]

const relationships = Object.entries(relationshipLabels) as [Relationship, string][]

interface Draft {
  contributor_name: string
  relationship: Relationship
  message_title: string
  message_content: string
  signature: string
  displayed_anonymously: boolean
}

const emptyDraft: Draft = {
  contributor_name: "",
  relationship: "friend",
  message_title: "",
  message_content: "",
  signature: "",
  displayed_anonymously: false,
}

type PageState = "loading" | "locked" | "ready" | "missing" | "error"

function draftKey(slug: string) {
  return `everpages:draft:${slug}`
}

function readDraft(slug: string): Draft | null {
  try {
    const raw = window.localStorage.getItem(draftKey(slug))
    if (!raw) return null
    const parsed = JSON.parse(raw) as Partial<Draft>
    return { ...emptyDraft, ...parsed }
  } catch {
    return null
  }
}

function sealDate(choice: string, custom: string): string | undefined {
  const now = new Date()
  if (choice === "1y" || choice === "5y") {
    const years = choice === "1y" ? 1 : 5
    const target = new Date(now)
    target.setFullYear(target.getFullYear() + years)
    return target.toISOString()
  }
  if (choice === "custom" && custom) {
    const target = new Date(`${custom}T09:00:00`)
    if (Number.isNaN(target.getTime())) return undefined
    return target.toISOString()
  }
  return undefined
}

export function BookWritePage() {
  const { slug = "" } = useParams()
  const navigate = useNavigate()
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  const [state, setState] = useState<PageState>("loading")
  const [info, setInfo] = useState<PublicDiaryInfo | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [draft, setDraft] = useState<Draft>(emptyDraft)
  const [draftRestored, setDraftRestored] = useState(false)
  const [website, setWebsite] = useState("")
  const [memoryDate, setMemoryDate] = useState("")
  const [sealChoice, setSealChoice] = useState("none")
  const [customSeal, setCustomSeal] = useState("")
  const [showPreview, setShowPreview] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [formError, setFormError] = useState<string | null>(null)

  const load = useCallback(async () => {
    setState("loading")
    setLoadError(null)
    try {
      const diary = await getPublicDiary(slug)
      setInfo(diary)
      setState("ready")
    } catch (caught) {
      if (caught instanceof ApiError && caught.status === 401) {
        setState("locked")
        return
      }
      if (caught instanceof ApiError && caught.status === 404) {
        setState("missing")
        return
      }
      setLoadError(caught instanceof Error ? caught.message : "Could not open this book.")
      setState("error")
    }
  }, [slug])

  useEffect(() => {
    void load()
  }, [load])

  useEffect(() => {
    const saved = readDraft(slug)
    if (saved) {
      setDraft(saved)
      setDraftRestored(true)
    }
  }, [slug])

  useEffect(() => {
    try {
      const hasText =
        draft.message_content.trim() ||
        draft.message_title.trim() ||
        draft.contributor_name.trim()
      if (hasText) {
        window.localStorage.setItem(draftKey(slug), JSON.stringify(draft))
      }
    } catch {
      // Private mode or a full storage area must not block writing.
    }
  }, [draft, slug])

  const characterCount = draft.message_content.length
  const unlockAt = useMemo(
    () => sealDate(sealChoice, customSeal),
    [sealChoice, customSeal],
  )

  function update<K extends keyof Draft>(key: K, value: Draft[K]) {
    setDraft((current) => ({ ...current, [key]: value }))
  }

  function insertPrompt(prompt: string) {
    setDraft((current) => {
      const body = current.message_content
      const next = body.trim() ? `${body.trimEnd()}\n\n${prompt} ` : `${prompt} `
      return { ...current, message_content: next.slice(0, MAX_CONTENT) }
    })
    textareaRef.current?.focus()
  }

  function wrapSelection(marker: string) {
    const textarea = textareaRef.current
    if (!textarea) return
    const start = textarea.selectionStart
    const end = textarea.selectionEnd
    const body = draft.message_content
    const selected = body.slice(start, end) || "your words"
    const next = `${body.slice(0, start)}${marker}${selected}${marker}${body.slice(end)}`
    update("message_content", next.slice(0, MAX_CONTENT))
    requestAnimationFrame(() => {
      textarea.focus()
      textarea.setSelectionRange(start + marker.length, start + marker.length + selected.length)
    })
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!info) return

    const content = draft.message_content.trim()
    if (!content) {
      setFormError("Write a few words before you send them.")
      return
    }
    if (content.length > MAX_CONTENT) {
      setFormError(`Please keep your words under ${MAX_CONTENT} characters.`)
      return
    }
    if (!info.allow_anonymous && !draft.displayed_anonymously && !draft.contributor_name.trim()) {
      setFormError("Please add your name, or ask the owner to allow anonymous entries.")
      return
    }
    if (sealChoice === "custom" && !unlockAt) {
      setFormError("Choose a future date for the sealed letter.")
      return
    }

    setFormError(null)
    setSubmitting(true)
    try {
      const response = await submitPublicContribution(slug, {
        contributor_name: draft.contributor_name.trim() || undefined,
        relationship: draft.relationship,
        message_title: draft.message_title.trim() || undefined,
        message_content: content,
        signature: draft.signature.trim() || undefined,
        associated_memory_date: memoryDate
          ? new Date(`${memoryDate}T12:00:00`).toISOString()
          : undefined,
        displayed_anonymously: draft.displayed_anonymously,
        unlock_at: unlockAt,
        website: website || undefined,
        form_token: info.form_token,
      })
      try {
        window.localStorage.removeItem(draftKey(slug))
      } catch {
        // Ignore storage failures after a successful send.
      }
      navigate(`/book/${slug}/success`, {
        state: { pending: response.pending_approval },
        replace: true,
      })
    } catch (caught) {
      if (caught instanceof ApiError && caught.status === 429) {
        setFormError(
          "Too many entries from this connection. Please wait a little while and try again.",
        )
      } else if (caught instanceof ApiError && caught.status === 413) {
        setFormError("Your entry is too large. Keep it under 5000 characters.")
      } else {
        setFormError(caught instanceof Error ? caught.message : "Could not send your words.")
      }
    } finally {
      setSubmitting(false)
    }
  }

  if (state === "locked") {
    return <PasswordGate slug={slug} onUnlocked={() => void load()} />
  }

  if (state === "missing") {
    return (
      <div className="container flex max-w-md flex-col items-center py-24 text-center">
        <h1 className="text-3xl font-light">This page is not open.</h1>
        <p className="mt-3 text-sm text-brown-muted">
          The book does not exist, is private, or the owner closed it.
        </p>
        <Button asChild variant="outline" className="mt-7">
          <Link to="/">Return home</Link>
        </Button>
      </div>
    )
  }

  if (state !== "ready" || !info) {
    return (
      <div className="container flex min-h-[40vh] items-center justify-center">
        {state === "loading" ? (
          <p className="flex items-center gap-2 text-sm text-brown-soft" role="status">
            <Loader2 className="size-4 animate-spin" aria-hidden="true" />
            Opening a fresh page…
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
    <div className="container max-w-3xl py-10 sm:py-14">
      <Link
        to={`/book/${slug}`}
        className="inline-flex items-center gap-1.5 text-sm text-brown-muted underline-offset-4 hover:underline"
      >
        <ArrowLeft className="size-3.5" aria-hidden="true" />
        Back to the book
      </Link>

      <header className="mt-6 text-center">
        <Badge variant="rose" className="gap-1.5">
          <Feather className="size-3" aria-hidden="true" />
          Leave a Memory
        </Badge>
        <h1 className="mt-4 text-balance font-serif text-3xl font-light sm:text-4xl">
          A page for {info.owner_display_name}
        </h1>
        <p className="mx-auto mt-3 max-w-xl text-sm leading-relaxed text-brown-muted">
          Take your time. One honest paragraph is enough. Your words go only into
          this book.
        </p>
      </header>

      {draftRestored && (
        <p className="mt-5 text-center text-xs text-brown-soft" role="status">
          We restored the draft you started earlier.
        </p>
      )}

      <div className="mt-7 flex flex-wrap justify-center gap-2">
        {prompts.map((prompt) => (
          <button
            key={prompt}
            type="button"
            onClick={() => insertPrompt(prompt)}
            className="rounded-full border border-beige-dark/60 bg-parchment-200/50 px-3 py-1.5 text-xs text-brown-muted transition-colors hover:border-rose/40 hover:text-brown"
          >
            {prompt}
          </button>
        ))}
      </div>

      <Card className="mt-7">
        <CardHeader>
          <CardTitle className="text-xl">Your words</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-5" noValidate>
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <label htmlFor="contributor-name" className="text-sm font-medium text-brown">
                  Your name {info.allow_anonymous ? "(optional)" : ""}
                </label>
                <Input
                  id="contributor-name"
                  value={draft.contributor_name}
                  maxLength={80}
                  onChange={(event) => update("contributor_name", event.target.value)}
                  placeholder="How should the owner know you?"
                  autoComplete="name"
                />
              </div>
              <div className="space-y-1.5">
                <label htmlFor="relationship" className="text-sm font-medium text-brown">
                  You are their…
                </label>
                <select
                  id="relationship"
                  value={draft.relationship}
                  onChange={(event) => update("relationship", event.target.value as Relationship)}
                  className="h-10 w-full rounded-md border border-input bg-ivory-50 px-3 text-sm text-brown shadow-ink focus-visible:border-rose/60"
                >
                  {relationships.map(([value, label]) => (
                    <option key={value} value={value}>
                      {label}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {info.allow_anonymous && (
              <label className="flex items-start gap-3 rounded-md border border-beige/70 bg-parchment-200/30 p-3 text-sm text-brown-muted">
                <input
                  type="checkbox"
                  checked={draft.displayed_anonymously}
                  onChange={(event) => update("displayed_anonymously", event.target.checked)}
                  className="mt-0.5 size-4 accent-rose"
                />
                <span>
                  Show this as anonymous. Your name and signature will not be
                  stored at all.
                </span>
              </label>
            )}

            <div className="space-y-1.5">
              <label htmlFor="message-title" className="text-sm font-medium text-brown">
                A short title (optional)
              </label>
              <Input
                id="message-title"
                value={draft.message_title}
                maxLength={120}
                onChange={(event) => update("message_title", event.target.value)}
                placeholder="The summer we never forgot"
              />
            </div>

            <div className="space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <label htmlFor="message-content" className="text-sm font-medium text-brown">
                  Your memory
                </label>
                <div className="flex items-center gap-1">
                  <button
                    type="button"
                    onClick={() => wrapSelection("**")}
                    aria-label="Bold"
                    className="rounded p-1.5 text-brown-muted hover:bg-parchment-200/70"
                  >
                    <Bold className="size-3.5" aria-hidden="true" />
                  </button>
                  <button
                    type="button"
                    onClick={() => wrapSelection("*")}
                    aria-label="Italic"
                    className="rounded p-1.5 text-brown-muted hover:bg-parchment-200/70"
                  >
                    <Italic className="size-3.5" aria-hidden="true" />
                  </button>
                </div>
              </div>
              <textarea
                id="message-content"
                ref={textareaRef}
                value={draft.message_content}
                maxLength={MAX_CONTENT}
                rows={10}
                required
                onChange={(event) => update("message_content", event.target.value)}
                placeholder="A memory, a thank you, a wish for the future…"
                className="w-full rounded-md border border-input bg-ivory-50 px-3 py-3 font-serif text-base leading-relaxed text-brown shadow-ink placeholder:text-brown-soft/70 focus-visible:border-rose/60"
              />
              <div className="flex justify-between text-xs text-brown-soft">
                <span>Use **bold** and *italic*. Plain text only.</span>
                <span aria-live="polite">
                  {characterCount} / {MAX_CONTENT}
                </span>
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <label htmlFor="signature" className="text-sm font-medium text-brown">
                  Signature (optional)
                </label>
                <Input
                  id="signature"
                  value={draft.signature}
                  maxLength={80}
                  onChange={(event) => update("signature", event.target.value)}
                  placeholder="— Sam"
                  disabled={draft.displayed_anonymously}
                />
              </div>
              <div className="space-y-1.5">
                <label htmlFor="memory-date" className="text-sm font-medium text-brown">
                  When did this happen? (optional)
                </label>
                <Input
                  id="memory-date"
                  type="date"
                  value={memoryDate}
                  max={new Date().toISOString().slice(0, 10)}
                  onChange={(event) => setMemoryDate(event.target.value)}
                />
              </div>
            </div>

            <div className="space-y-2">
              <label htmlFor="seal-choice" className="text-sm font-medium text-brown">
                Seal this letter until… (optional)
              </label>
              <select
                id="seal-choice"
                value={sealChoice}
                onChange={(event) => setSealChoice(event.target.value)}
                className="h-10 w-full rounded-md border border-input bg-ivory-50 px-3 text-sm text-brown shadow-ink focus-visible:border-rose/60"
              >
                <option value="none">Do not seal it — show it now</option>
                <option value="1y">One year from today</option>
                <option value="5y">Five years from today</option>
                <option value="custom">A date I choose</option>
              </select>
              {sealChoice === "custom" && (
                <Input
                  type="date"
                  aria-label="Seal until date"
                  value={customSeal}
                  onChange={(event) => setCustomSeal(event.target.value)}
                />
              )}
              {unlockAt && (
                <p className="flex items-center gap-1.5 text-xs text-brown-soft">
                  <Lock className="size-3" aria-hidden="true" />
                  Nobody can read it before {new Date(unlockAt).toLocaleDateString()}.
                </p>
              )}
            </div>

            {/* Honeypot: hidden from people, filled by simple bots. */}
            <div hidden aria-hidden="true">
              <label htmlFor="website">Website</label>
              <input
                id="website"
                name="website"
                tabIndex={-1}
                autoComplete="off"
                value={website}
                onChange={(event) => setWebsite(event.target.value)}
              />
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <Button
                type="button"
                variant="outline"
                onClick={() => setShowPreview((value) => !value)}
              >
                <Eye className="size-4" aria-hidden="true" />
                {showPreview ? "Hide preview" : "Preview my words"}
              </Button>
              <Button type="submit" variant="rose" disabled={submitting}>
                {submitting ? (
                  <>
                    <Loader2 className="size-4 animate-spin" aria-hidden="true" />
                    Placing your words…
                  </>
                ) : (
                  <>
                    <Send className="size-4" aria-hidden="true" />
                    Send my words
                  </>
                )}
              </Button>
            </div>

            {formError && (
              <p className="text-sm text-destructive" role="alert">
                {formError}
              </p>
            )}

            {showPreview && (
              <section
                aria-labelledby="preview-heading"
                className="paper-texture paper-edge rounded-lg p-5"
              >
                <h2 id="preview-heading" className="font-serif text-lg text-brown-ink">
                  {draft.message_title.trim() || "Your words"}
                </h2>
                <p className="mt-1 text-xs text-brown-soft">
                  {draft.displayed_anonymously
                    ? "A friend"
                    : draft.contributor_name.trim() || "A friend"}{" "}
                  · {relationshipLabels[draft.relationship]}
                </p>
                <RichText
                  text={draft.message_content || "Nothing written yet."}
                  className="mt-3 space-y-2 text-sm leading-relaxed text-brown-muted"
                />
                {draft.signature.trim() && !draft.displayed_anonymously && (
                  <p className="mt-3 text-sm text-brown-soft">{draft.signature}</p>
                )}
              </section>
            )}
          </form>
        </CardContent>
      </Card>
    </div>
  )
}
