import { Link } from "react-router-dom"
import { motion } from "framer-motion"
import { BookHeart, Feather, Lock, MailOpen, Sparkles } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"

const fade = {
  hidden: { opacity: 0, y: 10 },
  show: { opacity: 1, y: 0 },
}

const fadeContainer = {
  hidden: {},
  show: { transition: { staggerChildren: 0.08 } },
}

const features = [
  {
    icon: Feather,
    title: "Slam-book entries",
    body: "Friends leave notes, memories, compliments and wishes in your diary. Every entry keeps its author and its date.",
  },
  {
    icon: Lock,
    title: "Time capsules",
    body: "Seal a memory until a date you choose. It stays locked, private and safe until the day it opens.",
  },
  {
    icon: MailOpen,
    title: "Future letters",
    body: "Write to someone you love and let EverPages deliver the letter later, in a quieter season.",
  },
]

/** Temporary landing page: proves the design foundation, not the product. */
export function HomePage() {
  return (
    <div className="container py-14 sm:py-20">
      <motion.section
        variants={fadeContainer}
        initial="hidden"
        animate="show"
        className="mx-auto max-w-3xl text-center"
      >
        <motion.div variants={fade} className="flex justify-center">
          <Badge variant="rose" className="gap-2">
            <Sparkles className="size-3" aria-hidden="true" />
            Foundation preview
          </Badge>
        </motion.div>

        <motion.h1
          variants={fade}
          className="mt-7 text-balance text-4xl font-light leading-[1.08] sm:text-6xl"
        >
          Keep the words your
          <span className="ink-underline mx-2 italic text-brown">people</span>
          wrote for you.
        </motion.h1>

        <motion.p variants={fade} className="prose-lede mx-auto mt-6 max-w-xl text-pretty">
          EverPages is a quiet home for slam-book notes, shared memories and letters
          that arrive later. Warm paper, deep ink, and nothing you did not choose to keep.
        </motion.p>

        <motion.div variants={fade} className="mt-9 flex flex-wrap items-center justify-center gap-3">
          <Button asChild size="lg">
            <Link to="/connection">Check the foundation</Link>
          </Button>
          <Button asChild size="lg" variant="outline">
            <Link to="/connection">Database status</Link>
          </Button>
        </motion.div>
      </motion.section>

      <motion.div
        initial="hidden"
        whileInView="show"
        viewport={{ once: true, amount: 0.3 }}
        variants={fadeContainer}
        className="mx-auto mt-16 grid max-w-5xl gap-5 sm:grid-cols-3"
      >
        {features.map(({ icon: Icon, title, body }) => (
          <motion.div key={title} variants={fade}>
            <Card className="h-full">
              <CardContent className="space-y-3 p-6">
                <span className="inline-flex size-9 items-center justify-center rounded-full border border-rose/25 bg-rose/10 text-rose-dark">
                  <Icon className="size-4" aria-hidden="true" />
                </span>
                <h2 className="font-serif text-lg font-medium">{title}</h2>
                <p className="text-sm leading-relaxed text-brown-muted">{body}</p>
              </CardContent>
            </Card>
          </motion.div>
        ))}
      </motion.div>

      <motion.figure
        initial={{ opacity: 0, y: 16 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true, amount: 0.4 }}
        transition={{ duration: 0.6, ease: "easeOut" }}
        className="paper-texture paper-edge relative mx-auto mt-16 max-w-2xl rounded-[var(--radius)] p-8 sm:p-10"
      >
        <span className="absolute -top-3 left-8 inline-flex items-center gap-1.5 rounded-full bg-rose px-3 py-1 text-[0.65rem] font-medium uppercase tracking-[0.18em] text-ivory">
          <BookHeart className="size-3" aria-hidden="true" />
          Sample entry
        </span>
        <blockquote className="font-serif text-xl font-light italic leading-relaxed text-brown sm:text-2xl">
          “You always made the last day of term feel like the first. Thank you for
          keeping my secrets and for laughing at my worst jokes.”
        </blockquote>
        <figcaption className="mt-5 text-sm text-brown-soft">
          — A friend, in your diary · kept for always
        </figcaption>
      </motion.figure>
    </div>
  )
}
