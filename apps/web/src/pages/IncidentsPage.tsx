import { useMemo, useState } from 'react'

import { RefreshButton } from '../components/RefreshButton'
import { useIncidents, type IncidentFilter } from '../hooks/useIncidents'
import type { ServiceOverview } from '../types/service'
import { formatDateTime, formatDuration } from '../utils/format'

const filters: Array<{ label: string; value: IncidentFilter }> = [
  { label: 'All', value: 'all' },
  { label: 'Open', value: 'open' },
  { label: 'Resolved', value: 'resolved' },
]

export function IncidentsPage({ services }: { services: ServiceOverview[] }) {
  const [filter, setFilter] = useState<IncidentFilter>('all')
  const { incidents, status, error, refresh } = useIncidents(filter)
  const serviceNames = useMemo(
    () => new Map(services.map((service) => [service.id, service.name])),
    [services],
  )

  return (
    <>
      <section className="page-heading">
        <div>
          <p className="eyebrow">Incident management</p>
          <h1>Incidents</h1>
          <p className="page-description">
            Outages detected automatically from consecutive health-check
            failures.
          </p>
        </div>
        <RefreshButton onClick={refresh} loading={status === 'loading'} />
      </section>

      <section className="incidents-section">
        <div className="section-heading incidents-toolbar">
          <div>
            <p className="eyebrow">Timeline</p>
            <h2>Incident history</h2>
          </div>
          <div className="filter-group" aria-label="Filter incidents">
            {filters.map((option) => (
              <button
                className={
                  filter === option.value ? 'filter-active' : undefined
                }
                type="button"
                key={option.value}
                onClick={() => setFilter(option.value)}
                aria-pressed={filter === option.value}
              >
                {option.label}
              </button>
            ))}
          </div>
        </div>

        {status === 'loading' && (
          <div className="history-loading" aria-label="Loading incidents">
            Loading incidents…
          </div>
        )}

        {status === 'error' && (
          <div className="state-panel state-panel-error" role="alert">
            <span className="state-icon" aria-hidden="true">
              !
            </span>
            <div>
              <h3>Could not load incidents</h3>
              <p>{error}</p>
            </div>
            <button type="button" onClick={refresh}>
              Try again
            </button>
          </div>
        )}

        {status === 'success' && incidents.length === 0 && (
          <div className="state-panel state-panel-empty">
            <span className="state-icon state-icon-success" aria-hidden="true">
              ✓
            </span>
            <div>
              <h3>No {filter === 'all' ? '' : `${filter} `}incidents</h3>
              <p>
                {filter === 'all'
                  ? 'No outage has crossed the incident threshold.'
                  : `There are no ${filter} incidents to show.`}
              </p>
            </div>
          </div>
        )}

        {status === 'success' && incidents.length > 0 && (
          <div className="incident-list">
            {incidents.map((incident) => (
              <article className="incident-row" key={incident.id}>
                <div className="incident-main">
                  <span
                    className={`incident-marker incident-marker-${incident.status}`}
                    aria-hidden="true"
                  />
                  <div>
                    <div className="incident-title-line">
                      <h3>
                        {serviceNames.get(incident.service_id) ??
                          'Unknown service'}
                      </h3>
                      <span
                        className={`incident-status incident-status-${incident.status}`}
                      >
                        {incident.status}
                      </span>
                    </div>
                    <p>
                      Started {formatDateTime(incident.started_at)} · Duration{' '}
                      <strong className="incident-duration">
                        {formatDuration(
                          incident.started_at,
                          incident.resolved_at,
                        )}
                      </strong>
                    </p>
                  </div>
                </div>
                <div className="incident-resolution">
                  <span>
                    {incident.resolved_at ? 'Resolved at' : 'Current state'}
                  </span>
                  <strong>
                    {incident.resolved_at
                      ? formatDateTime(incident.resolved_at)
                      : 'Investigation open'}
                  </strong>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>
    </>
  )
}
