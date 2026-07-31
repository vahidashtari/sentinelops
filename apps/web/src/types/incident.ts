export type IncidentStatus = 'open' | 'resolved'

export interface Incident {
  id: string
  service_id: string
  status: IncidentStatus
  started_at: string
  resolved_at: string | null
}
