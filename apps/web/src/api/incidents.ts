import type { Incident, IncidentStatus } from '../types/incident'
import { ApiRequestError, fetchJson } from './client'

export async function fetchIncidents(
  status: IncidentStatus | 'all',
  signal?: AbortSignal,
): Promise<Incident[]> {
  const query = status === 'all' ? '' : `?${new URLSearchParams({ status })}`
  const payload = await fetchJson(`/incidents${query}`, signal)

  if (!Array.isArray(payload)) {
    throw new ApiRequestError('The API returned an unexpected response.')
  }

  return payload as Incident[]
}
