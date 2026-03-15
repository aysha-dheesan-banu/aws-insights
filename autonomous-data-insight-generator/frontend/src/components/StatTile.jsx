import clsx from 'clsx'

export default function StatTile({ icon, label, value, sub, color = 'blue' }) {
  const colorMap = {
    blue:   'text-brand-400',
    green:  'text-emerald-400',
    red:    'text-red-400',
    yellow: 'text-yellow-400',
    purple: 'text-purple-400',
  }
  return (
    <div className="stat-tile">
      <span className="text-2xl">{icon}</span>
      <span className={clsx('text-2xl font-bold', colorMap[color])}>{value}</span>
      <span className="text-xs text-surface-muted font-medium uppercase tracking-wide">{label}</span>
      {sub && <span className="text-xs text-surface-muted">{sub}</span>}
    </div>
  )
}
