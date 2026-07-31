import { useCallback, useEffect, useState } from 'react'

import { fetchServiceChecks } from '../api/checks'
import type { CheckHistory } from '../types/check'

const PAGE_SIZE = 10
const emptyHistory: CheckHistory = {
  items: [],
  total: 0,
  limit: PAGE_SIZE,
  offset: 0,
}

export function useCheckHistory(serviceId: string) {
  const [page, setPage] = useState(0)
  const [history, setHistory] = useState(emptyHistory)
  const [status, setStatus] = useState<'loading' | 'success' | 'error'>(
    'loading',
  )
  const [error, setError] = useState<string | null>(null)

  useEffect(() => setPage(0), [serviceId])

  const load = useCallback(
    (signal?: AbortSignal) => {
      setStatus('loading')
      setError(null)
      return fetchServiceChecks(serviceId, {
        limit: PAGE_SIZE,
        offset: page * PAGE_SIZE,
        signal,
      }).then(
        (payload) => {
          setHistory(payload)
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
    [page, serviceId],
  )

  useEffect(() => {
    const controller = new AbortController()
    void load(controller.signal)
    return () => controller.abort()
  }, [load])

  return {
    history,
    status,
    error,
    page,
    pageCount: Math.max(1, Math.ceil(history.total / PAGE_SIZE)),
    previousPage: () => setPage((current) => Math.max(0, current - 1)),
    nextPage: () =>
      setPage((current) =>
        (current + 1) * PAGE_SIZE < history.total ? current + 1 : current,
      ),
    refresh: () => void load(),
  }
}
