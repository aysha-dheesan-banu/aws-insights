import { useNavigate } from 'react-router-dom'
import { useState } from 'react'
import { useInsights } from '../hooks/useApi'
import { CategoryBadge } from '../components/Badges'
import Spinner, { EmptyState } from '../components/States'
import Chart from '../components/Chart'
import { DARK_LAYOUT } from '../utils/format'
import clsx from 'clsx'

const CAT_BORDER = {
  anomaly: 'border-red-500/50',
  growth:  'border-emerald-500/50',
  product: 'border-brand-500/50',
  region:  'border-purple-500/50',
  risk:    'border-orange-500/50',
}

const CATEGORIES = ['all', 'anomaly', 'growth', 'product', 'region', 'risk']

export default function InsightsPage() {
  const navigate = useNavigate()
  const { data, loading } = useInsights()
  const [filter, setFilter] = useState('all')

  if (loading) return <Spinner />

  const insights = data?.auto_insights ?? []

  if (insights.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-32 gap-6 text-center">
        <span className="text-6xl">💡</span>
        <div>
          <h2 className="text-xl font-semibold mb-2">No insights yet</h2>
          <p className="text-surface-muted text-sm max-w-sm">
            Upload a dataset and run the pipeline to generate automated insights.
          </p>
        </div>
        <button onClick={() => navigate('/upload')} className="btn-primary px-6 py-2.5">
          Upload Dataset →
        </button>
      </div>
    )
  }
  const filtered = filter === 'all' ? insights : insights.filter(i => i.category === filter)

  // Impact score bar chart
  const barTrace = [{
    x: insights.map(i => i.title),
    y: insights.map(i => i.impact_score),
    type: 'bar', name: '',
    text: insights.map(i => `${i.title}<br>Score: ${i.impact_score}/100`),
    hoverinfo: 'text',
    marker: {
      color: insights.map(i => {
        const m = { anomaly: '#f87171', growth: '#34d399', product: '#60a5fa', region: '#a78bfa', risk: '#fb923c' }
        return m[i.category] ?? '#8b949e'
      }),
      opacity: 0.9,
    },
  }]

  return (
    <div className="space-y-6">
      {/* Impact chart */}
      <div className="card">
        <h2 className="text-sm font-semibold text-surface-muted mb-3">
          Insight Impact Scores
        </h2>
        <Chart
          data={barTrace}
          layout={{
            ...DARK_LAYOUT,
            showlegend: false,
            yaxis: { ...DARK_LAYOUT.yaxis, range: [0, 110], title: { text: 'Score / 100' } },
            xaxis: { ...DARK_LAYOUT.xaxis, tickangle: -20 },
          }}
          style={{ minHeight: 240 }}
        />
      </div>

      {/* Filter tabs */}
      <div className="flex flex-wrap gap-2">
        {CATEGORIES.map(cat => (
          <button
            key={cat}
            onClick={() => setFilter(cat)}
            className={clsx(
              'px-3 py-1.5 rounded-lg text-xs font-medium transition-colors',
              filter === cat
                ? 'bg-brand-600 text-white'
                : 'bg-surface-card border border-surface-border text-surface-muted hover:text-white'
            )}
          >
            {cat === 'all' ? `All (${insights.length})` : cat}
          </button>
        ))}
      </div>

      {/* Insight cards */}
      {filtered.length === 0
        ? <EmptyState message="No insights in this category." />
        : (
          <div className="space-y-3">
            {filtered.map((ins, i) => (
              <div
                key={i}
                className={clsx('card border-l-4', CAT_BORDER[ins.category] ?? 'border-surface-border')}
              >
                <div className="flex items-start justify-between gap-4 mb-2">
                  <div className="flex items-center gap-2 flex-wrap">
                    <CategoryBadge category={ins.category} />
                    <span className="font-semibold text-sm">{ins.title}</span>
                  </div>
                  <div className="shrink-0 text-right">
                    <span className="text-xs text-surface-muted">Impact</span>
                    <div className="text-brand-400 font-bold text-sm">{ins.impact_score.toFixed(0)}/100</div>
                  </div>
                </div>
                <p className="text-sm text-gray-300 leading-relaxed">{ins.sentence}</p>
                {/* Score bar */}
                <div className="mt-3 h-1 bg-surface-border rounded-full overflow-hidden">
                  <div
                    className="h-full bg-brand-500 rounded-full transition-all duration-500"
                    style={{ width: `${Math.min(ins.impact_score, 100)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        )
      }
    </div>
  )
}
