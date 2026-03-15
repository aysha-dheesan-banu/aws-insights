import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAnomalies } from '../hooks/useApi'
import { SeverityBadge } from '../components/Badges'
import Spinner, { EmptyState } from '../components/States'
import Chart from '../components/Chart'
import { fmt, DARK_LAYOUT } from '../utils/format'
import clsx from 'clsx'

const SEV_ORDER = ['critical', 'high', 'medium', 'low']

export default function AnomaliesPage() {
  const navigate = useNavigate()
  const { data, loading } = useAnomalies()
  const [sevFilter, setSevFilter] = useState('all')
  const [sortCol,   setSortCol]   = useState('revenue')
  const [sortDir,   setSortDir]   = useState('desc')

  if (loading) return <Spinner />

  const ad = data ?? {}

  if (!data || Object.keys(data).length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-32 gap-6 text-center">
        <span className="text-6xl">⚠️</span>
        <div>
          <h2 className="text-xl font-semibold mb-2">No anomaly data yet</h2>
          <p className="text-surface-muted text-sm max-w-sm">
            Upload a dataset to run anomaly detection using Z-score and IQR methods.
          </p>
        </div>
        <button onClick={() => navigate('/upload')} className="btn-primary px-6 py-2.5">
          Upload Dataset →
        </button>
      </div>
    )
  }
  const bounds   = ad.bounds   ?? {}
  const methods  = ad.method_counts ?? {}
  const sevDist  = ad.severity_dist ?? {}
  const allRows  = ad.anomalies ?? []

  const filtered = sevFilter === 'all'
    ? allRows
    : allRows.filter(a => a.severity === sevFilter)

  const sorted = [...filtered].sort((a, b) => {
    const av = a[sortCol] ?? 0, bv = b[sortCol] ?? 0
    return sortDir === 'asc' ? av - bv : bv - av
  })

  const toggleSort = (col) => {
    if (sortCol === col) setSortDir(d => d === 'asc' ? 'desc' : 'asc')
    else { setSortCol(col); setSortDir('desc') }
  }

  // ── Charts ─────────────────────────────────────────────────────────────────
  const sevColors = { critical: '#f87171', high: '#fb923c', medium: '#fbbf24', low: '#34d399' }

  const donutTrace = [{
    labels: Object.keys(sevDist),
    values: Object.values(sevDist),
    type: 'pie', hole: 0.55, name: '',
    marker: { colors: Object.keys(sevDist).map(k => sevColors[k] ?? '#8b949e') },
    textinfo: 'percent+label',
    hoverinfo: 'label+percent+value',
  }]

  const mVals = [methods.zscore_only ?? 0, methods.iqr_only ?? 0, methods.both ?? 0]
  const methodTrace = [{
    x: ['Z-Score Only', 'IQR Only', 'Both Methods'],
    y: mVals,
    type: 'bar', name: '',
    text: ['Z-Score Only', 'IQR Only', 'Both Methods'].map((l, i) => `${l}: ${mVals[i]}`),
    hoverinfo: 'text',
    marker: { color: ['#60a5fa', '#34d399', '#f87171'], opacity: 0.9 },
  }]

  const nonCrit = allRows.filter(a => a.severity !== 'critical')
  const crit    = allRows.filter(a => a.severity === 'critical')
  const scatterTrace = [
    {
      x: nonCrit.map(a => a.date),
      y: nonCrit.map(a => a.revenue),
      mode: 'markers', type: 'scatter', name: 'Anomaly',
      text: nonCrit.map(a => `${a.sale_id}<br>$${Number(a.revenue).toLocaleString()}`),
      hoverinfo: 'text',
      marker: { color: '#fb923c', size: 7, opacity: 0.7 },
    },
    {
      x: crit.map(a => a.date),
      y: crit.map(a => a.revenue),
      mode: 'markers', type: 'scatter', name: 'Critical',
      text: crit.map(a => `${a.sale_id}<br>$${Number(a.revenue).toLocaleString()}`),
      hoverinfo: 'text',
      marker: { color: '#f87171', size: 11, symbol: 'x', line: { width: 2 } },
    },
  ]

  const SortIcon = ({ col }) => sortCol === col
    ? <span className="ml-1">{sortDir === 'asc' ? '↑' : '↓'}</span>
    : <span className="ml-1 opacity-30">↕</span>

  return (
    <div className="space-y-6">
      {/* Bounds summary */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
        {[
          { label: 'Total Anomalies',  value: fmt.number(ad.total),                  color: 'text-red-400'    },
          { label: 'Critical',         value: fmt.number(sevDist.critical ?? 0),      color: 'text-red-400'    },
          { label: 'High',             value: fmt.number(sevDist.high ?? 0),           color: 'text-orange-400' },
          { label: 'Z-Score Threshold',value: `±${bounds.zscore?.threshold ?? 3}`,    color: 'text-brand-400'  },
          { label: 'IQR Multiplier',   value: bounds.iqr?.multiplier ?? 1.5,          color: 'text-brand-400'  },
          { label: 'Std Deviation',    value: fmt.currency(bounds.std_dev),           color: 'text-yellow-400' },
        ].map(({ label, value, color }) => (
          <div key={label} className="card text-center py-4">
            <div className={`text-xl font-bold ${color}`}>{value}</div>
            <div className="text-xs text-surface-muted mt-1">{label}</div>
          </div>
        ))}
      </div>

      {/* Charts row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="card">
          <h2 className="text-sm font-semibold text-surface-muted mb-2">Severity Distribution</h2>
          <Chart data={donutTrace} layout={{ ...DARK_LAYOUT, margin: { t: 20, b: 20, l: 20, r: 20 }, showlegend: true }} />
        </div>
        <div className="card">
          <h2 className="text-sm font-semibold text-surface-muted mb-2">Detection Method Breakdown</h2>
          <Chart data={methodTrace} layout={{ ...DARK_LAYOUT, showlegend: false }} />
        </div>
        <div className="card">
          <h2 className="text-sm font-semibold text-surface-muted mb-2">Anomalies Over Time</h2>
          <Chart data={scatterTrace} layout={{ ...DARK_LAYOUT, showlegend: true }} />
        </div>
      </div>

      {/* Filter + table */}
      <div className="card">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-3">
          <h2 className="text-sm font-semibold">Anomaly Records ({filtered.length})</h2>
          <div className="flex gap-2 flex-wrap">
            {['all', ...SEV_ORDER].map(s => (
              <button
                key={s}
                onClick={() => setSevFilter(s)}
                className={clsx(
                  'px-3 py-1 rounded-lg text-xs font-medium transition-colors',
                  sevFilter === s
                    ? 'bg-brand-600 text-white'
                    : 'bg-surface-border/40 text-surface-muted hover:text-white'
                )}
              >
                {s === 'all' ? `All (${allRows.length})` : s}
              </button>
            ))}
          </div>
        </div>

        {sorted.length === 0
          ? <EmptyState message="No anomalies match this filter." />
          : (
            <div className="overflow-x-auto">
              <table className="table-base">
                <thead>
                  <tr>
                    <th>Sale ID</th>
                    <th>Date</th>
                    <th>Product</th>
                    <th>Region</th>
                    <th className="cursor-pointer select-none" onClick={() => toggleSort('revenue')}>
                      Revenue <SortIcon col="revenue" />
                    </th>
                    <th className="cursor-pointer select-none" onClick={() => toggleSort('z_score')}>
                      Z-Score <SortIcon col="z_score" />
                    </th>
                    <th>Severity</th>
                    <th>Methods</th>
                  </tr>
                </thead>
                <tbody>
                  {sorted.map((a, i) => (
                    <tr key={i}>
                      <td className="font-mono text-xs text-brand-400">{a.sale_id}</td>
                      <td className="text-surface-muted">{a.date}</td>
                      <td>{a.product}</td>
                      <td>{a.region}</td>
                      <td className="font-semibold text-red-400">{fmt.currency(a.revenue)}</td>
                      <td className="font-mono">{fmt.decimal(a.z_score, 2)}</td>
                      <td><SeverityBadge level={a.severity} /></td>
                      <td className="text-xs text-surface-muted">
                        {[a.flagged_by_zscore && 'Z-score', a.flagged_by_iqr && 'IQR']
                          .filter(Boolean).join(', ')}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )
        }
      </div>
    </div>
  )
}
