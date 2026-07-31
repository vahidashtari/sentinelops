import { useMemo } from 'react'

import { ServiceCard } from './components/ServiceCard'
import { SummaryCard } from './components/SummaryCard'
import { useServiceOverview } from './hooks/useServiceOverview'
import type { ServiceStatus } from './types/service'
import './App.css'

const STATUS_ORDER: ServiceStatus[] = ['down', 'up', 'paused', 'unknown']

function RefreshIcon() {
  return (
    <svg aria-hidden="true" viewBox="0 0 20 20">
      <path d="M16.5 6.5V2.75m0 0h-3.75m3.75 0-2.42 2.42a6.5 6.5 0 1 0 1.48 6.83" />
    </svg>
  )
}

function App() {
  const { services, status, error, refresh } = useServiceOverview()
  const environmentLabel = import.meta.env.PROD ? 'Production' : 'Local'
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
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="/" aria-label="SentinelOps home">
          <span className="brand-mark" aria-hidden="true">
            S
          </span>
          <span>SentinelOps</span>
        </a>

        <nav className="primary-nav" aria-label="Primary navigation">
          <a className="nav-link nav-link-active" href="#overview">
            Overview
          </a>
          <a className="nav-link" href="#services">
            Services
          </a>
          <span className="nav-link nav-link-muted" aria-disabled="true">
            Incidents
            <span className="soon-label">Soon</span>
          </span>
        </nav>

        <div className="environment-pill">
          <span className="environment-dot" aria-hidden="true" />
          {environmentLabel}
        </div>
      </header>

      <main>
        <section className="page-heading" id="overview">
          <div>
            <p className="eyebrow">Operations center</p>
            <h1>Service overview</h1>
            <p className="page-description">
              Live health and response data for every monitored endpoint.
            </p>
          </div>

          <button
            className="refresh-button"
            type="button"
            onClick={refresh}
            disabled={isLoading || isRefreshing}
          >
            <RefreshIcon />
            {isRefreshing ? 'Refreshing…' : 'Refresh data'}
          </button>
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
                {services.length}{' '}
                {services.length === 1 ? 'service' : 'services'}
              </span>
            )}
          </div>

          <div aria-live="polite">
            {isLoading && (
              <div className="service-grid" aria-label="Loading services">
                {[0, 1, 2].map((item) => (
                  <div
                    className="service-card service-card-skeleton"
                    key={item}
                  >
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
      </main>

      <footer>
        <span>SentinelOps v0.1.0</span>
        <span>Built for dependable operations.</span>
      </footer>
    </div>
  )
}

export default App
