import { useReportList } from '../hooks/useApi'
import Spinner, { ErrorBox, EmptyState } from '../components/States'

export default function ReportsPage() {
  const { data, loading, error } = useReportList()

  if (loading) return <Spinner />
  if (error)   return <ErrorBox message={error} />

  const reports = data?.reports ?? []

  return (
    <div className="space-y-4">
      <p className="text-sm text-surface-muted">
        All generated pipeline reports. Click a report to open the full interactive dashboard.
      </p>

      {reports.length === 0
        ? <EmptyState message="No reports found. Run the pipeline first." />
        : (
          <div className="space-y-3">
            {reports.map((r, i) => (
              <div key={i} className="card flex items-center justify-between gap-4 flex-wrap">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-brand-400 text-sm">{r.batch_id}</span>
                    {i === 0 && (
                      <span className="badge bg-emerald-500/20 text-emerald-400">Latest</span>
                    )}
                  </div>
                  <p className="text-xs text-surface-muted">
                    Generated: {new Date(r.generated_at).toLocaleString()}
                  </p>
                  <p className="text-xs text-surface-muted">
                    {r.total_records?.toLocaleString()} records &nbsp;·&nbsp;
                    ${r.total_revenue?.toLocaleString(undefined, { maximumFractionDigits: 0 })} revenue &nbsp;·&nbsp;
                    {r.anomaly_count} anomalies
                  </p>
                </div>
                <div className="flex gap-2">
                  <a
                    href={`/api/reports/${r.batch_id}/html?token=${localStorage.getItem('adig_token')}`}
                    target="_blank"
                    rel="noreferrer"
                    className="btn-primary text-xs"
                  >
                    Open Report ↗
                  </a>
                  <a
                    href={`/api/reports/${r.batch_id}/json?token=${localStorage.getItem('adig_token')}`}
                    target="_blank"
                    rel="noreferrer"
                    className="btn-ghost text-xs border border-surface-border"
                  >
                    JSON ↗
                  </a>
                </div>
              </div>
            ))}
          </div>
        )
      }
    </div>
  )
}
