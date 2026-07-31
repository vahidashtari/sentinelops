export function formatDateTime(value: string | null) {
  if (!value) return 'Never checked'

  return new Intl.DateTimeFormat(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(new Date(value))
}

export function formatInterval(seconds: number) {
  if (seconds < 60) return `${seconds}s`
  if (seconds % 60 === 0) return `${seconds / 60}m`
  return `${Math.round(seconds / 60)}m`
}

export function displayUrl(value: string) {
  try {
    const url = new URL(value)
    return `${url.hostname}${url.pathname === '/' ? '' : url.pathname}`
  } catch {
    return value
  }
}

export function formatDuration(startedAt: string, resolvedAt: string | null) {
  const end = resolvedAt ? new Date(resolvedAt).getTime() : Date.now()
  const durationMinutes = Math.max(
    0,
    Math.round((end - new Date(startedAt).getTime()) / 60_000),
  )

  if (durationMinutes < 60) return `${durationMinutes}m`
  const hours = Math.floor(durationMinutes / 60)
  const minutes = durationMinutes % 60
  return minutes === 0 ? `${hours}h` : `${hours}h ${minutes}m`
}
