import { Navigate, useParams } from "react-router-dom"

/** Old shared links keep working: `/d/{slug}` now opens the public book. */
export function SharedDiaryPage() {
  const { slug = "" } = useParams()
  return <Navigate to={`/book/${slug}`} replace />
}
