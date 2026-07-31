import type { ServiceOverview } from '../types/service'
import { ApiRequestError, fetchJson } from './client'

export { ApiRequestError } from './client'

export async function fetchServiceOverview(
  signal?: AbortSignal,
): Promise<ServiceOverview[]> {
  const payload = await fetchJson('/services/overview', signal)
  if (!Array.isArray(payload)) {
    throw new ApiRequestError('The API returned an unexpected response.')
  }

  return payload as ServiceOverview[]
}
