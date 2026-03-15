export default function Spinner({ size = 'md' }) {
  const s = { sm: 'w-4 h-4', md: 'w-8 h-8', lg: 'w-12 h-12' }[size]
  return (
    <div className="flex items-center justify-center w-full py-12">
      <div className={`${s} border-2 border-surface-border border-t-brand-400 rounded-full animate-spin`} />
    </div>
  )
}

export function ErrorBox({ message }) {
  return (
    <div className="card border-red-500/30 bg-red-500/10 text-red-400 text-sm p-4">
      ⚠ {message ?? 'Something went wrong. Is the API server running?'}
    </div>
  )
}

export function EmptyState({ message = 'No data available.' }) {
  return (
    <div className="flex flex-col items-center justify-center py-20 text-surface-muted gap-3">
      <span className="text-4xl">📭</span>
      <p className="text-sm">{message}</p>
    </div>
  )
}
