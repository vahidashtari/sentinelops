interface SummaryCardProps {
  label: string
  value: number
  hint: string
  tone: 'neutral' | 'success' | 'danger' | 'warning'
}

export function SummaryCard({ label, value, hint, tone }: SummaryCardProps) {
  return (
    <article className={`summary-card summary-card-${tone}`}>
      <div className="summary-card-label">
        <span className="summary-indicator" aria-hidden="true" />
        {label}
      </div>
      <strong>{value}</strong>
      <p>{hint}</p>
    </article>
  )
}
