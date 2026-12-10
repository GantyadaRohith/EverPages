import * as React from "react"
import { cva, type VariantProps } from "class-variance-authority"

import { cn } from "@/lib/utils"

const badgeVariants = cva(
  "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[0.7rem] font-medium uppercase tracking-[0.12em]",
  {
    variants: {
      variant: {
        default: "border-beige-dark/60 bg-parchment-200 text-brown-muted",
        rose: "border-rose/30 bg-rose/10 text-rose-dark",
        success: "border-emerald-900/15 bg-emerald-800/10 text-emerald-900",
        warning: "border-amber-900/15 bg-amber-700/10 text-amber-900",
        outline: "border-beige-dark/60 bg-transparent text-brown-soft",
      },
    },
    defaultVariants: { variant: "default" },
  },
)

export interface BadgeProps
  extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

export function Badge({ className, variant, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ variant }), className)} {...props} />
}
