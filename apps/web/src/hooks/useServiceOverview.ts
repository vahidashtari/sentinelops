import { useCallback, useEffect, useState } from 'react'

import { fetchServiceOverview } from '../api/services'
import type { ServiceOverview } from '../types/service'

type RequestStatus = 'loading' | 'refreshing' | 'success' | 'error'

interface ServiceOverviewState {
  services: ServiceOverview[]
  status: RequestStatus
  error: string | null
}

const initialState: ServiceOverviewState = {
  services: [],
  status: 'loading',
  error: null,
}

export function useServiceOverview() {
  const [state, setState] = useState(initialState)

  const load = useCallback((signal?: AbortSignal) => {
    setState((current) => ({
      ...current,
      status: current.services.length > 0 ? 'refreshing' : 'loading',
      error: null,
    }))

    return fetchServiceOverview(signal).then(
      (services) => {
        setState({ services, status: 'success', error: null })
      },
      (error: unknown) => {
        if (error instanceof DOMException && error.name === 'AbortError') {
          return
        }

        setState((current) => ({
          ...current,
          status: 'error',
          error:
            error instanceof Error
              ? error.message
              : 'An unexpected error occurred.',
        }))
      },
    )
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    void load(controller.signal)
    return () => controller.abort()
  }, [load])

  return {
    ...state,
    refresh: () => void load(),
  }
}
