interface RefreshButtonProps {
  onClick: () => void
  loading: boolean
  label?: string
}

function RefreshIcon() {
  return (
    <svg aria-hidden="true" viewBox="0 0 20 20">
      <path d="M16.5 6.5V2.75m0 0h-3.75m3.75 0-2.42 2.42a6.5 6.5 0 1 0 1.48 6.83" />
    </svg>
  )
}

export function RefreshButton({
  onClick,
  loading,
  label = 'Refresh data',
}: RefreshButtonProps) {
  return (
    <button
      className="refresh-button"
      type="button"
      onClick={onClick}
      disabled={loading}
    >
      <RefreshIcon />
      {loading ? 'Refreshing…' : label}
    </button>
  )
}
