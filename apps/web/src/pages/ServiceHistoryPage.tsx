import { RefreshButton } from '../components/RefreshButton'
import { useCheckHistory } from '../hooks/useCheckHistory'
import type { ServiceOverview } from '../types/service'
import { displayUrl, formatDateTime } from '../utils/format'

interface ServiceHistoryPageProps {
  service: ServiceOverview | undefined
  servicesLoading: boolean
  serviceId: string
}

export function ServiceHistoryPage({
  service,
  servicesLoading,
  serviceId,
}: ServiceHistoryPageProps) {
  const {
    history,
    status,
    error,
    page,
    pageCount,
    previousPage,
    nextPage,
    refresh,
  } = useCheckHistory(serviceId)

  if (servicesLoading) {
    return <div className="page-loading">Loading service details…</div>
  }

  if (!service) {
    return (
      <div className="state-panel state-panel-error" role="alert">
        <span className="state-icon" aria-hidden="true">
          !
        </span>
        <div>
          <h3>Service not found</h3>
          <p>This service is unavailable or may have been deleted.</p>
        </div>
        <a className="panel-link" href="#overview">
          Back to overview
        </a>
      </div>
    )
  }

  return (
    <>
      <nav className="breadcrumbs" aria-label="Breadcrumb">
        <a href="#overview">Services</a>
        <span aria-hidden="true">/</span>
        <span>{service.name}</span>
      </nav>

      <section className="page-heading page-heading-detail">
        <div>
          <p className="eyebrow">Service timeline</p>
          <h1>{service.name}</h1>
          <a
            className="service-url-large"
            href={service.url}
            target="_blank"
            rel="noreferrer"
          >
            {displayUrl(service.url)} <span aria-hidden="true">↗</span>
          </a>
        </div>
        <RefreshButton onClick={refresh} loading={status === 'loading'} />
      </section>

      <section className="detail-summary" aria-label="Service summary">
        <div>
          <span>Current state</span>
          <strong
            className={`detail-status detail-status-${service.current_status}`}
          >
            {service.current_status}
          </strong>
        </div>
        <div>
          <span>Latest response</span>
          <strong>
            {service.last_response_time_ms === null
              ? '—'
              : `${service.last_response_time_ms} ms`}
          </strong>
        </div>
        <div>
          <span>Latest HTTP</span>
          <strong>{service.last_status_code ?? '—'}</strong>
        </div>
        <div>
          <span>Last checked</span>
          <strong>{formatDateTime(service.last_checked_at)}</strong>
        </div>
      </section>

      <section className="history-section">
        <div className="section-heading">
          <div>
            <p className="eyebrow">Health checks</p>
            <h2>Check history</h2>
          </div>
          {status === 'success' && (
            <span className="service-count">{history.total} results</span>
          )}
        </div>

        {status === 'loading' && (
          <div className="history-loading" aria-label="Loading check history">
            Loading check history…
          </div>
        )}

        {status === 'error' && (
          <div className="state-panel state-panel-error" role="alert">
            <span className="state-icon" aria-hidden="true">
              !
            </span>
            <div>
              <h3>Could not load check history</h3>
              <p>{error}</p>
            </div>
            <button type="button" onClick={refresh}>
              Try again
            </button>
          </div>
        )}

        {status === 'success' && history.items.length === 0 && (
          <div className="state-panel state-panel-empty">
            <span className="state-icon" aria-hidden="true">
              ·
            </span>
            <div>
              <h3>No checks recorded</h3>
              <p>The first completed health check will appear here.</p>
            </div>
          </div>
        )}

        {status === 'success' && history.items.length > 0 && (
          <div className="history-table-shell">
            <div className="history-table-scroll">
              <table>
                <thead>
                  <tr>
                    <th scope="col">Checked at</th>
                    <th scope="col">Result</th>
                    <th scope="col">HTTP</th>
                    <th scope="col">Response</th>
                    <th scope="col">Detail</th>
                  </tr>
                </thead>
                <tbody>
                  {history.items.map((check) => (
                    <tr key={check.id}>
                      <td>
                        <time dateTime={check.checked_at}>
                          {formatDateTime(check.checked_at)}
                        </time>
                      </td>
                      <td>
                        <span
                          className={`check-result check-result-${check.status}`}
                        >
                          <span aria-hidden="true" />
                          {check.status}
                        </span>
                      </td>
                      <td>{check.status_code ?? '—'}</td>
                      <td>{check.response_time_ms} ms</td>
                      <td className="history-error-message">
                        {check.error_message ?? '—'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="pagination">
              <span>
                Page {page + 1} of {pageCount}
              </span>
              <div>
                <button
                  type="button"
                  onClick={previousPage}
                  disabled={page === 0}
                >
                  Previous
                </button>
                <button
                  type="button"
                  onClick={nextPage}
                  disabled={page + 1 >= pageCount}
                >
                  Next
                </button>
              </div>
            </div>
          </div>
        )}
      </section>
    </>
  )
}
