export type CheckStatus = 'success' | 'failure'

export interface CheckResult {
  id: string
  service_id: string
  status: CheckStatus
  status_code: number | null
  response_time_ms: number
  error_message: string | null
  checked_at: string
}

export interface CheckHistory {
  items: CheckResult[]
  total: number
  limit: number
  offset: number
}
