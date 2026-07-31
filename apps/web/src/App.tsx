import { useDashboardRoute } from './hooks/useDashboardRoute'
import { useServiceOverview } from './hooks/useServiceOverview'
import { IncidentsPage } from './pages/IncidentsPage'
import { OverviewPage } from './pages/OverviewPage'
import { ServiceHistoryPage } from './pages/ServiceHistoryPage'
import packageMetadata from '../package.json'
import './App.css'

function App() {
  const route = useDashboardRoute()
  const serviceOverview = useServiceOverview()
  const environmentLabel = import.meta.env.PROD ? 'Production' : 'Local'

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="#overview" aria-label="SentinelOps home">
          <span className="brand-mark" aria-hidden="true">
            S
          </span>
          <span>SentinelOps</span>
        </a>

        <nav className="primary-nav" aria-label="Primary navigation">
          <a
            className={`nav-link ${route.name !== 'incidents' ? 'nav-link-active' : ''}`}
            href="#overview"
            aria-current={route.name !== 'incidents' ? 'page' : undefined}
          >
            Overview
          </a>
          <a
            className={`nav-link ${route.name === 'incidents' ? 'nav-link-active' : ''}`}
            href="#incidents"
            aria-current={route.name === 'incidents' ? 'page' : undefined}
          >
            Incidents
          </a>
        </nav>

        <div className="environment-pill">
          <span className="environment-dot" aria-hidden="true" />
          {environmentLabel}
        </div>
      </header>

      <main>
        {route.name === 'overview' && <OverviewPage {...serviceOverview} />}
        {route.name === 'service' && (
          <ServiceHistoryPage
            service={serviceOverview.services.find(
              (service) => service.id === route.serviceId,
            )}
            servicesLoading={serviceOverview.status === 'loading'}
            serviceId={route.serviceId}
          />
        )}
        {route.name === 'incidents' && (
          <IncidentsPage services={serviceOverview.services} />
        )}
      </main>

      <footer>
        <span>SentinelOps v{packageMetadata.version}</span>
        <span>Built for dependable operations.</span>
      </footer>
    </div>
  )
}

export default App
