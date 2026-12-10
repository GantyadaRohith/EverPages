import { useCallback, useEffect, useState } from "react"
import { Link, useParams } from "react-router-dom"
import { motion } from "framer-motion"
import { BookHeart, Feather, Loader2 } from "lucide-react"

import { PasswordGate } from "@/components/public/password-gate"
import { RichText } from "@/components/shared/rich-text"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { ApiError } from "@/lib/api-client"
import { formatDateTime } from "@/lib/utils"
import { getPublicDiary, listPublicEntries } from "@/services/public"
import {
  relationshipLabels,
  type PublicDiaryInfo,
  type PublicEntry,
} from "@/types/public"

type PageState = "loading" | "locked" | "ready" | "missing" | "error"

export function BookPage() {
  const { slug = "" } = useParams()
  const [state, setState] = useState<PageState>("loading")
  const [info, setInfo] = useState<PublicDiaryInfo | null>(null)
  const [entries, setEntries] = useState<PublicEntry[]>([])
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(async () => {
    setState("loading")
    setError(null)
    try {
      const diary = await getPublicDiary(slug)
      setInfo(diary)
      if (diary.show_entries_publicly) {
        const listed = await listPublicEntries(slug)
        setEntries(listed.data)
      } else {
        setEntries([])
      }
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
      setError(caught instanceof Error ? caught.message : "Could not open this book.")
      setState("error")
    }
  }, [slug])

  useEffect(() => {
    void load()
  }, [load])

  if (state === "locked") {
    return <PasswordGate slug={slug} onUnlocked={() => void load()} />
  }

  if (state === "missing") {
    return (
      <div className="container flex max-w-md flex-col items-center py-24 text-center">
        <h1 className="text-3xl font-light">This page is not open.</h1>
        <p className="mt-3 text-sm leading-relaxed text-brown-muted">
          The book does not exist, is private, or the owner closed it.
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
            Opening the book…
          </p>
        ) : (
          <p className="text-sm text-destructive" role="alert">
            {error}
          </p>
        )}
      </div>
    )
  }

  return (
    <div className="container max-w-3xl py-12 sm:py-16">
      <motion.header
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.45 }}
        className="text-center"
      >
        <Badge variant="rose" className="gap-1.5">
          <BookHeart className="size-3" aria-hidden="true" />
          A shared book
        </Badge>
        <h1 className="mt-5 text-balance font-serif text-4xl font-light leading-tight sm:text-5xl">
          {info?.title}
        </h1>
        <p className="mt-3 text-sm text-brown-soft">
          Kept by {info?.owner_display_name}
        </p>
        {info?.introduction && (
          <p className="mx-auto mt-5 max-w-xl whitespace-pre-line text-pretty text-sm leading-relaxed text-brown-muted">
            {info.introduction}
          </p>
        )}
      </motion.header>

      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.1 }}
        className="mt-9 flex justify-center"
      >
        <Button asChild size="lg" variant="rose">
          <Link to={`/book/${slug}/write`}>
            <Feather className="size-4" aria-hidden="true" />
            Leave a Memory
          </Link>
        </Button>
      </motion.div>

      <Card className="mt-10">
        <CardContent className="space-y-2 p-6 text-center text-sm leading-relaxed text-brown-muted">
          <p>
            Thank you for being here. A few honest words mean more than a perfect
            one. Write what you remember, and it will stay in this little book.
          </p>
          {info?.moderation_enabled && (
            <p className="text-xs text-brown-soft">
              The owner will read new entries before they appear in the book.
            </p>
          )}
        </CardContent>
      </Card>

      {info?.show_entries_publicly && (
        <section aria-labelledby="public-entries-heading" className="mt-12">
          <h2 id="public-entries-heading" className="font-serif text-2xl font-light">
            Words already kept
          </h2>
          {entries.length === 0 ? (
            <p className="mt-4 text-sm text-brown-muted">
              No public entries yet. You could write the first one.
            </p>
          ) : (
            <ul className="mt-5 space-y-4">
              {entries.map((entry, index) => (
                <li
                  key={`${entry.created_at}-${index}`}
                  className="paper-texture paper-edge rounded-lg p-5"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <p className="font-serif text-lg text-brown-ink">
                      {entry.contributor_name ?? "A friend"}
                    </p>
                    <Badge variant="outline">
                      {relationshipLabels[entry.relationship]}
                    </Badge>
                  </div>
                  {entry.message_title && (
                    <p className="mt-1 text-sm font-medium text-brown">
                      {entry.message_title}
                    </p>
                  )}
                  <RichText
                    text={entry.message_content}
                    className="mt-3 space-y-2 text-sm leading-relaxed text-brown-muted"
                  />
                  <p className="mt-3 text-xs text-brown-soft">
                    {entry.signature ? `${entry.signature} · ` : ""}
                    {formatDateTime(entry.created_at)}
                  </p>
                </li>
              ))}
            </ul>
          )}
        </section>
      )}
    </div>
  )
}
