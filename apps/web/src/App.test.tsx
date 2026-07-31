import { render, screen } from '@testing-library/react'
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
  beforeEach(() => vi.stubGlobal('fetch', vi.fn()))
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
})
