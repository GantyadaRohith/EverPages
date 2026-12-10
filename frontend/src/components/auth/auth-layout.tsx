import type { ReactNode } from "react"
import { motion } from "framer-motion"

/** Paper-sheet layout used by the sign-in and sign-up pages. */
export function AuthLayout({
  eyebrow,
  title,
  subtitle,
  children,
  footer,
}: {
  eyebrow: string
  title: string
  subtitle: string
  children: ReactNode
  footer: ReactNode
}) {
  return (
    <div className="container flex justify-center py-14 sm:py-20">
      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, ease: "easeOut" }}
        className="w-full max-w-md"
      >
        <div className="paper-texture paper-edge rounded-[var(--radius)] p-7 sm:p-9">
          <p className="eyebrow">{eyebrow}</p>
          <h1 className="mt-2 font-serif text-3xl font-light">{title}</h1>
          <p className="mt-3 text-sm leading-relaxed text-brown-muted">{subtitle}</p>
          <div className="mt-7">{children}</div>
        </div>
        <div className="mt-6 text-center text-sm text-brown-soft">{footer}</div>
      </motion.div>
    </div>
  )
}
