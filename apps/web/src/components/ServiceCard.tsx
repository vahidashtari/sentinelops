import type { ServiceOverview, ServiceStatus } from '../types/service'

const statusCopy: Record<
  ServiceStatus,
  { label: string; description: string }
> = {
  up: { label: 'Operational', description: 'Latest check passed' },
  down: { label: 'Needs attention', description: 'Latest check failed' },
  paused: { label: 'Paused', description: 'Monitoring is disabled' },
  unknown: { label: 'Awaiting first check', description: 'No check data yet' },
}

function formatCheckedAt(value: string | null) {
  if (!value) return 'Never checked'

  return new Intl.DateTimeFormat(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(new Date(value))
}

function formatInterval(seconds: number) {
  if (seconds < 60) return `${seconds}s`
  if (seconds % 60 === 0) return `${seconds / 60}m`
  return `${Math.round(seconds / 60)}m`
}

function displayUrl(value: string) {
  try {
    const url = new URL(value)
    return `${url.hostname}${url.pathname === '/' ? '' : url.pathname}`
  } catch {
    return value
  }
}

export function ServiceCard({ service }: { service: ServiceOverview }) {
  const copy = statusCopy[service.current_status]

  return (
    <article className={`service-card service-card-${service.current_status}`}>
      <div className="service-card-header">
        <div className="service-identity">
          <span className="service-avatar" aria-hidden="true">
            {service.name.slice(0, 1).toUpperCase()}
          </span>
          <div>
            <h3>{service.name}</h3>
            <a href={service.url} target="_blank" rel="noreferrer">
              {displayUrl(service.url)}
              <span aria-hidden="true">↗</span>
              <span className="sr-only"> (opens in a new tab)</span>
            </a>
          </div>
        </div>
        <span className={`status-badge status-badge-${service.current_status}`}>
          <span aria-hidden="true" />
          {copy.label}
        </span>
      </div>

      <div className="service-metrics">
        <div>
          <span>Response time</span>
          <strong>
            {service.last_response_time_ms === null
              ? '—'
              : `${service.last_response_time_ms} ms`}
          </strong>
        </div>
        <div>
          <span>HTTP status</span>
          <strong>{service.last_status_code ?? '—'}</strong>
        </div>
        <div>
          <span>Check interval</span>
          <strong>{formatInterval(service.check_interval_seconds)}</strong>
        </div>
      </div>

      <div className="service-card-footer">
        <span>{copy.description}</span>
        <time dateTime={service.last_checked_at ?? undefined}>
          {formatCheckedAt(service.last_checked_at)}
        </time>
      </div>
    </article>
  )
}
