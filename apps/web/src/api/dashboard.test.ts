import { afterEach, describe, expect, it, vi } from 'vitest'

import { fetchServiceChecks } from './checks'
import { fetchIncidents } from './incidents'

describe('dashboard API clients', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('requests one page of service check history', async () => {
    const history = { items: [], total: 0, limit: 10, offset: 20 }
    const fetchMock = vi
      .fn()
      .mockResolvedValue(new Response(JSON.stringify(history), { status: 200 }))
    vi.stubGlobal('fetch', fetchMock)

    await expect(
      fetchServiceChecks('service/with spaces', { limit: 10, offset: 20 }),
    ).resolves.toEqual(history)
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/services/service%2Fwith%20spaces/checks?limit=10&offset=20',
      { headers: { Accept: 'application/json' }, signal: undefined },
    )
  })

  it('adds an incident status filter only when requested', async () => {
    const fetchMock = vi
      .fn()
      .mockImplementation(() =>
        Promise.resolve(new Response(JSON.stringify([]), { status: 200 })),
      )
    vi.stubGlobal('fetch', fetchMock)

    await fetchIncidents('all')
    await fetchIncidents('open')

    expect(fetchMock).toHaveBeenNthCalledWith(1, '/api/incidents', {
      headers: { Accept: 'application/json' },
      signal: undefined,
    })
    expect(fetchMock).toHaveBeenNthCalledWith(2, '/api/incidents?status=open', {
      headers: { Accept: 'application/json' },
      signal: undefined,
    })
  })
})
