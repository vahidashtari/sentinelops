import type { CheckHistory } from '../types/check'
import { ApiRequestError, fetchJson } from './client'

interface CheckHistoryOptions {
  limit: number
  offset: number
  signal?: AbortSignal
}

export async function fetchServiceChecks(
  serviceId: string,
  { limit, offset, signal }: CheckHistoryOptions,
): Promise<CheckHistory> {
  const query = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
  })
  const payload = await fetchJson(
    `/services/${encodeURIComponent(serviceId)}/checks?${query}`,
    signal,
  )

  if (
    typeof payload !== 'object' ||
    payload === null ||
    !('items' in payload) ||
    !Array.isArray(payload.items) ||
    !('total' in payload) ||
    typeof payload.total !== 'number'
  ) {
    throw new ApiRequestError('The API returned an unexpected response.')
  }

  return payload as CheckHistory
}
