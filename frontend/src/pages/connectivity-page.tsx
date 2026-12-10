import { motion } from "framer-motion"
import { AlertCircle, CheckCircle2, Database, Loader2, RefreshCw, Server } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { useHealth } from "@/hooks/use-health"
import { config } from "@/lib/config"
import { formatDateTime } from "@/lib/utils"

function StatusBadge({ ok, label }: { ok: boolean; label: string }) {
  return (
    <Badge variant={ok ? "success" : "warning"}>
      {ok ? <CheckCircle2 className="size-3" /> : <AlertCircle className="size-3" />}
      {label}
    </Badge>
  )
}

/** Temporary page: proves frontend-to-backend-to-MongoDB communication. */
export function ConnectivityPage() {
  const { state, databaseError, retry } = useHealth()

  const api = state.phase === "ready" ? state.api : null
  const database = state.phase === "ready" ? state.database : null

  return (
    <div className="container max-w-3xl py-14">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="eyebrow">Milestone 1</p>
          <h1 className="mt-2 text-3xl font-light sm:text-4xl">Connection check</h1>
          <p className="mt-3 max-w-xl text-sm leading-relaxed text-brown-muted">
            This page calls the FastAPI health endpoints directly. It shows the real
            state of the API and the database. Nothing here is simulated.
          </p>
        </div>
        <Button variant="outline" size="sm" onClick={() => void retry()}>
          <RefreshCw className="size-3.5" aria-hidden="true" />
          Run again
        </Button>
      </div>

      <p className="mt-6 rounded-md border border-beige/70 bg-parchment-100/70 px-3 py-2 font-mono text-xs text-brown-muted">
        API base URL: {config.apiBaseUrl}
      </p>

      <div className="mt-6 grid gap-4">
        <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}>
          <Card>
            <CardHeader className="flex-row items-start justify-between space-y-0">
              <div className="space-y-1">
                <CardTitle className="flex items-center gap-2 text-lg">
                  <Server className="size-4 text-rose-dark" aria-hidden="true" />
                  FastAPI backend
                </CardTitle>
                <CardDescription>GET /api/v1/health</CardDescription>
              </div>
              {state.phase === "loading" && <Loader2 className="size-4 animate-spin text-brown-soft" />}
              {state.phase === "ready" && <StatusBadge ok label="Online" />}
              {state.phase === "error" && <StatusBadge ok={false} label="Offline" />}
            </CardHeader>
            <CardContent className="text-sm text-brown-muted">
              {state.phase === "loading" && <p>Contacting the API…</p>}
              {state.phase === "error" && (
                <p className="text-destructive">
                  {state.message} Start the backend with{" "}
                  <code className="rounded bg-parchment-200 px-1.5 py-0.5 text-xs">
                    uvicorn app.main:app --reload
                  </code>
                  .
                </p>
              )}
              {api && (
                <dl className="grid grid-cols-2 gap-x-4 gap-y-2 sm:grid-cols-4">
                  <div>
                    <dt className="eyebrow">Service</dt>
                    <dd className="mt-0.5">{api.service}</dd>
                  </div>
                  <div>
                    <dt className="eyebrow">Version</dt>
                    <dd className="mt-0.5">{api.version}</dd>
                  </div>
                  <div>
                    <dt className="eyebrow">Environment</dt>
                    <dd className="mt-0.5">{api.environment}</dd>
                  </div>
                  <div>
                    <dt className="eyebrow">Checked</dt>
                    <dd className="mt-0.5">{formatDateTime(api.timestamp)}</dd>
                  </div>
                </dl>
              )}
            </CardContent>
          </Card>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.08 }}
        >
          <Card>
            <CardHeader className="flex-row items-start justify-between space-y-0">
              <div className="space-y-1">
                <CardTitle className="flex items-center gap-2 text-lg">
                  <Database className="size-4 text-rose-dark" aria-hidden="true" />
                  MongoDB
                </CardTitle>
                <CardDescription>GET /api/v1/health/database</CardDescription>
              </div>
              {state.phase === "loading" && <Loader2 className="size-4 animate-spin text-brown-soft" />}
              {(database || databaseError) && (
                <StatusBadge
                  ok={Boolean(database?.connected)}
                  label={database?.connected ? "Connected" : "Unavailable"}
                />
              )}
              {state.phase === "error" && <Badge variant="outline">Unknown</Badge>}
            </CardHeader>
            <CardContent className="text-sm text-brown-muted">
              {state.phase === "loading" && <p>Checking the database…</p>}
              {state.phase === "error" && (
                <p>The API is offline, so the database state cannot be read.</p>
              )}
              {database && (
                <dl className="grid grid-cols-2 gap-x-4 gap-y-2 sm:grid-cols-4">
                  <div>
                    <dt className="eyebrow">Database</dt>
                    <dd className="mt-0.5">{database.database}</dd>
                  </div>
                  <div>
                    <dt className="eyebrow">Status</dt>
                    <dd className="mt-0.5">{database.status}</dd>
                  </div>
                  <div>
                    <dt className="eyebrow">Latency</dt>
                    <dd className="mt-0.5">
                      {database.latency_ms !== null ? `${database.latency_ms} ms` : "—"}
                    </dd>
                  </div>
                  <div>
                    <dt className="eyebrow">Checked</dt>
                    <dd className="mt-0.5">{formatDateTime(database.timestamp)}</dd>
                  </div>
                </dl>
              )}
              {databaseError && (
                <p className="mt-3 text-destructive">
                  {databaseError} Set <code className="text-xs">MONGODB_URI</code> in the root{" "}
                  <code className="text-xs">.env</code> file. See the README for Atlas steps.
                </p>
              )}
              {database?.error && (
                <p className="mt-3 text-destructive">Driver message: {database.error}</p>
              )}
            </CardContent>
          </Card>
        </motion.div>
      </div>

      <p className="mt-8 text-xs leading-relaxed text-brown-soft">
        This page is temporary. It will be replaced by the diary experience in a later
        milestone.
      </p>
    </div>
  )
}
