import { motion } from "framer-motion"
import { Outlet, ScrollRestoration } from "react-router-dom"

import { Footer } from "@/components/layout/footer"
import { Header } from "@/components/layout/header"

/** Site chrome shared by every public page. */
export function RootLayout() {
  return (
    <div className="flex min-h-screen flex-col bg-transparent">
      <Header />
      <motion.main
        id="main-content"
        className="flex-1"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ duration: 0.35, ease: "easeOut" }}
      >
        <Outlet />
      </motion.main>
      <Footer />
      <ScrollRestoration />
    </div>
  )
}
