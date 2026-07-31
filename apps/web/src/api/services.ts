import type { ServiceOverview } from '../types/service'

const configuredBaseUrl = import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, '')
const apiBaseUrl = configuredBaseUrl || '/api'

export class ApiRequestError extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'ApiRequestError'
  }
}

export async function fetchServiceOverview(
  signal?: AbortSignal,
): Promise<ServiceOverview[]> {
  const response = await fetch(`${apiBaseUrl}/services/overview`, {
    headers: { Accept: 'application/json' },
    signal,
  })

  if (!response.ok) {
    throw new ApiRequestError(
      `The API returned ${response.status} ${response.statusText}.`,
    )
  }

  const payload: unknown = await response.json()
  if (!Array.isArray(payload)) {
    throw new ApiRequestError('The API returned an unexpected response.')
  }

  return payload as ServiceOverview[]
}
