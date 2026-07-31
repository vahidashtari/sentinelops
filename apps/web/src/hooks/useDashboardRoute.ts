import { useEffect, useState } from 'react'

export type DashboardRoute =
  | { name: 'overview' }
  | { name: 'incidents' }
  | { name: 'service'; serviceId: string }

function readRoute(): DashboardRoute {
  const path = window.location.hash.replace(/^#\/?/, '')

  if (path === 'incidents') return { name: 'incidents' }
  if (path.startsWith('service/')) {
    const serviceId = path.slice('service/'.length)
    if (serviceId) return { name: 'service', serviceId }
  }

  return { name: 'overview' }
}

export function useDashboardRoute() {
  const [route, setRoute] = useState(readRoute)

  useEffect(() => {
    const updateRoute = () => setRoute(readRoute())
    window.addEventListener('hashchange', updateRoute)
    return () => window.removeEventListener('hashchange', updateRoute)
  }, [])

  return route
}
