import { Link, useLocation, useParams } from "react-router-dom"
import { motion } from "framer-motion"
import { BookHeart } from "lucide-react"

import { Button } from "@/components/ui/button"

export function BookSuccessPage() {
  const { slug = "" } = useParams()
  const location = useLocation()
  const pending = Boolean((location.state as { pending?: boolean } | null)?.pending)

  return (
    <div className="container flex max-w-xl flex-col items-center py-24 text-center">
      <motion.span
        initial={{ scale: 0.8, opacity: 0 }}
        animate={{ scale: 1, opacity: 1 }}
        transition={{ duration: 0.45 }}
        className="inline-flex size-14 items-center justify-center rounded-full border border-rose/25 bg-rose/10 text-rose-dark"
      >
        <BookHeart className="size-6" aria-hidden="true" />
      </motion.span>
      <motion.h1
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.1 }}
        className="mt-6 text-balance font-serif text-3xl font-light leading-snug sm:text-4xl"
      >
        Your words have found their place in this little book. Thank you for
        leaving a piece of yourself here.
      </motion.h1>
      {pending && (
        <p className="mt-5 text-sm leading-relaxed text-brown-muted">
          The owner will review your entry before it appears in the book.
        </p>
      )}
      <div className="mt-8 flex flex-wrap justify-center gap-3">
        <Button asChild variant="outline">
          <Link to={`/book/${slug}`}>Back to the book</Link>
        </Button>
        <Button asChild variant="ghost">
          <Link to="/">Visit EverPages</Link>
        </Button>
      </div>
    </div>
  )
}
