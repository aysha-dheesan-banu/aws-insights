export const fmt = {
  currency: (v) => v == null ? '—' : `$${Number(v).toLocaleString('en-US', { minimumFractionDigits: 0, maximumFractionDigits: 0 })}`,
  number:   (v) => v == null ? '—' : Number(v).toLocaleString('en-US'),
  pct:      (v) => v == null ? '—' : `${Number(v) >= 0 ? '+' : ''}${Number(v).toFixed(1)}%`,
  decimal:  (v, d = 2) => v == null ? '—' : Number(v).toFixed(d),
}

export const PLOTLY_COLORS = [
  '#60a5fa', '#34d399', '#f87171', '#fbbf24',
  '#a78bfa', '#fb923c', '#38bdf8', '#4ade80',
  '#e879f9', '#2dd4bf', '#facc15', '#f472b6',
]

export const DARK_LAYOUT = {
  paper_bgcolor: 'transparent',
  plot_bgcolor:  'transparent',
  font: { family: 'Inter, sans-serif', color: '#e6edf3', size: 12 },
  hovermode: 'closest',
  xaxis: { gridcolor: '#1e2530', linecolor: '#30363d', tickfont: { color: '#8b949e' } },
  yaxis: { gridcolor: '#1e2530', linecolor: '#30363d', tickfont: { color: '#8b949e' } },
  margin: { t: 36, b: 40, l: 56, r: 16 },
  hoverlabel: { bgcolor: '#0d1117', bordercolor: '#30363d', font: { color: '#e6edf3', size: 13 } },
  legend: { bgcolor: 'transparent', font: { color: '#8b949e' } },
}
