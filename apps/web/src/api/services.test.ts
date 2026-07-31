import { afterEach, describe, expect, it, vi } from 'vitest'

import { ApiRequestError, fetchServiceOverview } from './services'

describe('fetchServiceOverview', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('returns service overview rows from the API', async () => {
    const payload = [
      {
        id: 'service-1',
        name: 'Payments API',
        url: 'https://payments.example.com/',
        check_interval_seconds: 30,
        is_active: true,
        created_at: '2026-07-31T10:00:00Z',
        updated_at: '2026-07-31T10:00:00Z',
        current_status: 'up',
        last_checked_at: '2026-07-31T10:01:00Z',
        last_response_time_ms: 38,
        last_status_code: 200,
      },
    ]
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify(payload), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      }),
    )
    vi.stubGlobal('fetch', fetchMock)

    await expect(fetchServiceOverview()).resolves.toEqual(payload)
    expect(fetchMock).toHaveBeenCalledWith('/api/services/overview', {
      headers: { Accept: 'application/json' },
      signal: undefined,
    })
  })

  it('raises a useful error for an unsuccessful response', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response(null, {
          status: 503,
          statusText: 'Service Unavailable',
        }),
      ),
    )

    await expect(fetchServiceOverview()).rejects.toEqual(
      new ApiRequestError('The API returned 503 Service Unavailable.'),
    )
  })

  it('rejects a response with an unexpected shape', async () => {
    vi.stubGlobal(
      'fetch',
      vi
        .fn()
        .mockResolvedValue(
          new Response(JSON.stringify({ items: [] }), { status: 200 }),
        ),
    )

    await expect(fetchServiceOverview()).rejects.toEqual(
      new ApiRequestError('The API returned an unexpected response.'),
    )
  })
})
