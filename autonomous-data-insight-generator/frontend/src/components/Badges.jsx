import clsx from 'clsx'

const SEV_STYLES = {
  critical: 'bg-red-500/20 text-red-400 border-red-500/30',
  high:     'bg-orange-500/20 text-orange-400 border-orange-500/30',
  medium:   'bg-yellow-500/20 text-yellow-400 border-yellow-500/30',
  low:      'bg-emerald-500/20 text-emerald-400 border-emerald-500/30',
}

const CAT_STYLES = {
  anomaly: 'bg-red-500/20 text-red-400',
  growth:  'bg-emerald-500/20 text-emerald-400',
  product: 'bg-brand-500/20 text-brand-400',
  region:  'bg-purple-500/20 text-purple-400',
  risk:    'bg-orange-500/20 text-orange-400',
}

export function SeverityBadge({ level }) {
  return (
    <span className={clsx('badge border', SEV_STYLES[level] ?? 'bg-surface-border text-surface-muted')}>
      {level}
    </span>
  )
}

export function CategoryBadge({ category }) {
  return (
    <span className={clsx('badge', CAT_STYLES[category] ?? 'bg-surface-border text-surface-muted')}>
      {category}
    </span>
  )
}
