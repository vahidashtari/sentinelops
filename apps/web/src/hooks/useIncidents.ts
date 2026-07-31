import { useCallback, useEffect, useState } from 'react'

import { fetchIncidents } from '../api/incidents'
import type { Incident, IncidentStatus } from '../types/incident'

export type IncidentFilter = IncidentStatus | 'all'

export function useIncidents(filter: IncidentFilter) {
  const [incidents, setIncidents] = useState<Incident[]>([])
  const [status, setStatus] = useState<'loading' | 'success' | 'error'>(
    'loading',
  )
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(
    (signal?: AbortSignal) => {
      setStatus('loading')
      setError(null)
      return fetchIncidents(filter, signal).then(
        (payload) => {
          setIncidents(payload)
          setStatus('success')
        },
        (requestError: unknown) => {
          if (
            requestError instanceof DOMException &&
            requestError.name === 'AbortError'
          ) {
            return
          }
          setStatus('error')
          setError(
            requestError instanceof Error
              ? requestError.message
              : 'An unexpected error occurred.',
          )
        },
      )
    },
    [filter],
  )

  useEffect(() => {
    const controller = new AbortController()
    void load(controller.signal)
    return () => controller.abort()
  }, [load])

  return { incidents, status, error, refresh: () => void load() }
}
