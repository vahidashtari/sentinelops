import { fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import App from './App'
import type { ServiceOverview } from './types/service'

const service: ServiceOverview = {
  id: 'service-1',
  name: 'Payments API',
  url: 'https://payments.example.com/health',
  check_interval_seconds: 30,
  is_active: true,
  created_at: '2026-07-31T10:00:00Z',
  updated_at: '2026-07-31T10:00:00Z',
  current_status: 'up',
  last_checked_at: '2026-07-31T10:01:00Z',
  last_response_time_ms: 38,
  last_status_code: 200,
}

describe('App', () => {
  beforeEach(() => {
    window.location.hash = ''
    vi.stubGlobal('fetch', vi.fn())
  })
  afterEach(() => vi.unstubAllGlobals())

  it('renders API-backed monitoring data', async () => {
    vi.mocked(fetch).mockResolvedValue(
      new Response(JSON.stringify([service]), { status: 200 }),
    )

    render(<App />)

    expect(await screen.findByText('Payments API')).toBeInTheDocument()
    expect(screen.getAllByText('Operational')).toHaveLength(2)
    expect(screen.getByText('38 ms')).toBeInTheDocument()
    expect(screen.getByText('payments.example.com/health')).toBeInTheDocument()
  })

  it('renders a useful empty state', async () => {
    vi.mocked(fetch).mockResolvedValue(
      new Response(JSON.stringify([]), { status: 200 }),
    )

    render(<App />)

    expect(await screen.findByText('No services yet')).toBeInTheDocument()
    expect(screen.getByText('0 services')).toBeInTheDocument()
  })

  it('renders a retryable error state', async () => {
    vi.mocked(fetch).mockResolvedValue(
      new Response(null, { status: 503, statusText: 'Service Unavailable' }),
    )

    render(<App />)

    expect(
      await screen.findByText('Could not load service data'),
    ).toBeInTheDocument()
    expect(
      screen.getByText('The API returned 503 Service Unavailable.'),
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Try again' })).toBeEnabled()
  })

  it('renders a service check history route', async () => {
    window.location.hash = '#service/service-1'
    vi.mocked(fetch).mockImplementation((input) => {
      const url = String(input)
      if (url.includes('/checks?')) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              items: [
                {
                  id: 'check-1',
                  service_id: 'service-1',
                  status: 'failure',
                  status_code: 503,
                  response_time_ms: 280,
                  error_message: 'Service unavailable.',
                  checked_at: '2026-07-31T10:03:00Z',
                },
              ],
              total: 1,
              limit: 10,
              offset: 0,
            }),
            { status: 200 },
          ),
        )
      }
      return Promise.resolve(
        new Response(JSON.stringify([service]), { status: 200 }),
      )
    })

    render(<App />)

    expect(
      await screen.findByRole('heading', { name: 'Check history' }),
    ).toBeInTheDocument()
    expect(await screen.findByText('Service unavailable.')).toBeInTheDocument()
    expect(screen.getByText('503')).toBeInTheDocument()
    expect(screen.getByText('Page 1 of 1')).toBeInTheDocument()
  })

  it('renders and filters incidents', async () => {
    window.location.hash = '#incidents'
    vi.mocked(fetch).mockImplementation((input) => {
      const url = String(input)
      if (url.includes('/incidents')) {
        return Promise.resolve(
          new Response(
            JSON.stringify([
              {
                id: 'incident-1',
                service_id: 'service-1',
                status: 'resolved',
                started_at: '2026-07-31T10:00:00Z',
                resolved_at: '2026-07-31T10:08:00Z',
              },
            ]),
            { status: 200 },
          ),
        )
      }
      return Promise.resolve(
        new Response(JSON.stringify([service]), { status: 200 }),
      )
    })

    render(<App />)

    expect(
      await screen.findByRole('heading', { name: 'Incident history' }),
    ).toBeInTheDocument()
    expect(await screen.findByText('8m')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'Resolved' }))

    await vi.waitFor(() =>
      expect(fetch).toHaveBeenCalledWith('/api/incidents?status=resolved', {
        headers: { Accept: 'application/json' },
        signal: expect.any(AbortSignal),
      }),
    )
  })
})
