import { useMemo } from 'react'

import { RefreshButton } from '../components/RefreshButton'
import { ServiceCard } from '../components/ServiceCard'
import { SummaryCard } from '../components/SummaryCard'
import type { ServiceOverview, ServiceStatus } from '../types/service'

const STATUS_ORDER: ServiceStatus[] = ['down', 'up', 'paused', 'unknown']

interface OverviewPageProps {
  services: ServiceOverview[]
  status: 'loading' | 'refreshing' | 'success' | 'error'
  error: string | null
  refresh: () => void
}

export function OverviewPage({
  services,
  status,
  error,
  refresh,
}: OverviewPageProps) {
  const counts = useMemo(
    () =>
      STATUS_ORDER.reduce<Record<ServiceStatus, number>>(
        (result, currentStatus) => {
          result[currentStatus] = services.filter(
            (service) => service.current_status === currentStatus,
          ).length
          return result
        },
        { up: 0, down: 0, paused: 0, unknown: 0 },
      ),
    [services],
  )
  const isLoading = status === 'loading'
  const isRefreshing = status === 'refreshing'

  return (
    <>
      <section className="page-heading" id="overview">
        <div>
          <p className="eyebrow">Operations center</p>
          <h1>Service overview</h1>
          <p className="page-description">
            Live health and response data for every monitored endpoint.
          </p>
        </div>

        <RefreshButton onClick={refresh} loading={isLoading || isRefreshing} />
      </section>

      <section className="summary-grid" aria-label="Monitoring summary">
        <SummaryCard
          label="Total services"
          value={services.length}
          hint="Registered endpoints"
          tone="neutral"
        />
        <SummaryCard
          label="Operational"
          value={counts.up}
          hint="Latest check passed"
          tone="success"
        />
        <SummaryCard
          label="Needs attention"
          value={counts.down}
          hint="Latest check failed"
          tone="danger"
        />
        <SummaryCard
          label="Paused"
          value={counts.paused}
          hint="Monitoring disabled"
          tone="warning"
        />
      </section>

      <section className="services-section" id="services">
        <div className="section-heading">
          <div>
            <p className="eyebrow">Inventory</p>
            <h2>Monitored services</h2>
          </div>
          {!isLoading && (
            <span className="service-count">
              {services.length} {services.length === 1 ? 'service' : 'services'}
            </span>
          )}
        </div>

        <div aria-live="polite">
          {isLoading && (
            <div className="service-grid" aria-label="Loading services">
              {[0, 1, 2].map((item) => (
                <div className="service-card service-card-skeleton" key={item}>
                  <span className="skeleton skeleton-title" />
                  <span className="skeleton skeleton-line" />
                  <span className="skeleton skeleton-metric" />
                </div>
              ))}
            </div>
          )}

          {status === 'error' && (
            <div className="state-panel state-panel-error" role="alert">
              <span className="state-icon" aria-hidden="true">
                !
              </span>
              <div>
                <h3>Could not load service data</h3>
                <p>{error}</p>
              </div>
              <button type="button" onClick={refresh}>
                Try again
              </button>
            </div>
          )}

          {status === 'success' && services.length === 0 && (
            <div className="state-panel state-panel-empty">
              <span className="state-icon" aria-hidden="true">
                +
              </span>
              <div>
                <h3>No services yet</h3>
                <p>
                  Register your first endpoint through the API to begin
                  monitoring it here.
                </p>
              </div>
            </div>
          )}

          {(status === 'success' || status === 'refreshing') &&
            services.length > 0 && (
              <div className="service-grid">
                {services.map((service) => (
                  <ServiceCard key={service.id} service={service} />
                ))}
              </div>
            )}
        </div>
      </section>
    </>
  )
}
