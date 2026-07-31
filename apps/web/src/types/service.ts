export type ServiceStatus = 'up' | 'down' | 'paused' | 'unknown'

export interface ServiceOverview {
  id: string
  name: string
  url: string
  check_interval_seconds: number
  is_active: boolean
  created_at: string
  updated_at: string
  current_status: ServiceStatus
  last_checked_at: string | null
  last_response_time_ms: number | null
  last_status_code: number | null
}
