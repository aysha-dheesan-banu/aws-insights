import { useLocation } from 'react-router-dom'
import { useLatestReport } from '../hooks/useApi'

const PAGE_TITLES = {
  '/dashboard': 'Dashboard',
  '/insights':  'Auto Insights',
  '/anomalies': 'Anomaly Detection',
  '/explorer':  'Data Explorer',
  '/reports':   'Reports',
  '/upload':    'Upload Dataset',
}

export default function Topbar() {
  const { pathname } = useLocation()
  const { data }     = useLatestReport()
  const title        = PAGE_TITLES[pathname] ?? 'ADIG'
  const batchId      = data?.batch_id ?? '—'
  const generatedAt  = data?.generated_at
    ? new Date(data.generated_at).toLocaleString()
    : '—'

  return (
    <header className="h-14 shrink-0 flex items-center justify-between
                        px-6 border-b border-surface-border bg-surface-card">
      <h1 className="text-base font-semibold">{title}</h1>
      <div className="flex items-center gap-4 text-xs text-surface-muted">
        <span>Batch: <span className="font-mono text-brand-400">{batchId}</span></span>
        <span>Last run: {generatedAt}</span>
        <a
          href="https://console.aws.amazon.com/glue"
          target="_blank"
          rel="noreferrer"
          className="btn-ghost text-xs py-1"
        >
          AWS Console ↗
        </a>
      </div>
    </header>
  )
}
