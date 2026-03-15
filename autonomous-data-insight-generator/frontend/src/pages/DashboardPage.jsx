import { useNavigate } from 'react-router-dom'
import { useSummary, useTimeSeries, useProductStats, useRegionStats } from '../hooks/useApi'
import StatTile from '../components/StatTile'
import Chart    from '../components/Chart'
import Spinner  from '../components/States'
import { fmt, PLOTLY_COLORS, DARK_LAYOUT } from '../utils/format'
import { getDomainConfig } from '../utils/domain'

export default function DashboardPage() {
  const navigate = useNavigate()
  const summary  = useSummary()
  const ts       = useTimeSeries()
  const products = useProductStats()
  const regions  = useRegionStats()

  if (summary.loading) return <Spinner />

  if (!summary.data || Object.keys(summary.data).length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-32 gap-6 text-center">
        <span className="text-6xl">📂</span>
        <div>
          <h2 className="text-xl font-semibold mb-2">No data yet</h2>
          <p className="text-surface-muted text-sm max-w-sm">
            Upload a CSV dataset to generate your first report.
            All charts and insights will appear here automatically.
          </p>
        </div>
        <button onClick={() => navigate('/upload')} className="btn-primary px-6 py-2.5">
          Upload Dataset →
        </button>
      </div>
    )
  }

  const s = summary.data ?? {}
  const rows = s.sample_rows || ts.data || []
  const { labels } = getDomainConfig(rows)

  const tiles = [
    { icon: '📋', label: 'Total Records',   value: fmt.number(s.total_records),   color: 'blue'   },
    { icon: '💰', label: labels.total_revenue, value: fmt.currency(s.total_revenue), color: 'green'  },
    { icon: '📊', label: labels.avg_revenue, value: fmt.currency(s.avg_revenue),   color: 'blue'   },
    { icon: '🔝', label: labels.max_revenue, value: fmt.currency(s.max_revenue),   color: 'yellow' },
    { icon: '📦', label: labels.unique_products, value: fmt.number(s.unique_products), color: 'purple' },
    { icon: '🌍', label: labels.region + 's',         value: fmt.number(s.unique_regions),  color: 'blue'   },
  ]

  // Revenue trend
  const trendData = ts.data ?? []
  const trendTrace = [
    {
      x: trendData.map(d => d.date),
      y: trendData.map(d => d.revenue),
      type: 'scatter', mode: 'lines',
      name: 'Daily Revenue',
      text: trendData.map(d => `${d.date}<br>Revenue: $${Number(d.revenue).toLocaleString()}`),
      hoverinfo: 'text',
      line: { color: '#60a5fa', width: 2 },
      fill: 'tozeroy', fillcolor: 'rgba(96,165,250,0.12)',
    },
    {
      x: trendData.map(d => d.date),
      y: trendData.map(d => d.rolling_7d),
      type: 'scatter', mode: 'lines',
      name: '7-Day Avg',
      text: trendData.map(d => `${d.date}<br>7-Day Avg: $${Number(d.rolling_7d).toLocaleString()}`),
      hoverinfo: 'text',
      line: { color: '#f87171', width: 2.5, dash: 'dot' },
    },
  ]

  // Product bar
  const prodData = products.data ?? []
  const prodTrace = [{
    x: prodData.map(d => d.product),
    y: prodData.map(d => d.revenue),
    type: 'bar', name: '',
    text: prodData.map(d => `${d.product}<br>Revenue: $${Number(d.revenue).toLocaleString()}`),
    hoverinfo: 'text',
    marker: { color: PLOTLY_COLORS.slice(0, prodData.length), opacity: 0.9 },
  }]

  // Region donut
  const regData = regions.data ?? []
  const regTrace = [{
    labels: regData.map(d => d.region),
    values: regData.map(d => d.revenue),
    type: 'pie', hole: 0.45, name: '',
    marker: { colors: PLOTLY_COLORS },
    textinfo: 'percent+label',
    hoverinfo: 'label+percent+value',
  }]

  // Units by category
  const catData = prodData.reduce((acc, d) => {
    acc[d.category] = (acc[d.category] ?? 0) + (d.units ?? 0)
    return acc
  }, {})
  const catKeys = Object.keys(catData)
  const catTrace = [{
    x: catKeys,
    y: Object.values(catData),
    type: 'bar', name: '',
    text: catKeys.map(k => `${k}<br>Units: ${Number(catData[k]).toLocaleString()}`),
    hoverinfo: 'text',
    marker: { color: PLOTLY_COLORS.slice(2, 2 + catKeys.length), opacity: 0.9 },
  }]

  // WoW region change
  const wowTrace = [{
    x: regData.map(d => d.region),
    y: regData.map(d => d.pct_change),
    type: 'bar', name: '',
    text: regData.map(d => `${d.region}<br>WoW Change: ${Number(d.pct_change).toFixed(1)}%`),
    hoverinfo: 'text',
    marker: {
      color: regData.map(d => d.pct_change >= 0 ? '#34d399' : '#f87171'),
      opacity: 0.9,
    },
  }]

  return (
    <div className="space-y-6">
      {/* KPI row */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-4">
        {tiles.map(t => <StatTile key={t.label} {...t} />)}
      </div>

      {/* Revenue trend */}
      <div className="card">
        <h2 className="text-sm font-semibold text-surface-muted mb-3">{labels.trend_title}</h2>
        <Chart
          data={trendTrace}
          layout={{ ...DARK_LAYOUT, showlegend: true }}
          style={{ minHeight: 260 }}
        />
      </div>

      {/* Product + Region */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="card">
          <h2 className="text-sm font-semibold text-surface-muted mb-3">{labels.by_product_title}</h2>
          <Chart data={prodTrace} layout={{ ...DARK_LAYOUT, showlegend: false }} />
        </div>
        <div className="card">
          <h2 className="text-sm font-semibold text-surface-muted mb-3">{labels.share_title}</h2>
          <Chart
            data={regTrace}
            layout={{ ...DARK_LAYOUT, margin: { t: 20, b: 20, l: 20, r: 20 }, showlegend: true }}
          />
        </div>
      </div>

      {/* Units by category + WoW region */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="card">
          <h2 className="text-sm font-semibold text-surface-muted mb-3">{labels.total_units} by Category</h2>
          <Chart data={catTrace} layout={{ ...DARK_LAYOUT, showlegend: false }} style={{ minHeight: 220 }} />
        </div>
        <div className="card">
          <h2 className="text-sm font-semibold text-surface-muted mb-3">Week-on-Week {labels.revenue} Change by {labels.region}</h2>
          <Chart
            data={wowTrace}
            layout={{
              ...DARK_LAYOUT,
              showlegend: false,
              yaxis: { ...DARK_LAYOUT.yaxis, ticksuffix: '%' },
            }}
            style={{ minHeight: 220 }}
          />
        </div>
      </div>
    </div>
  )
}
