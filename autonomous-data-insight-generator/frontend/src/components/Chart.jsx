import Plot from 'react-plotly.js'

const LAYOUT_BASE = {
  paper_bgcolor: 'transparent',
  plot_bgcolor:  'transparent',
  font:          { family: 'Inter, sans-serif', color: '#e6edf3', size: 12 },
  margin:        { t: 40, b: 40, l: 50, r: 20 },
  hovermode:     'closest',
  xaxis:         { gridcolor: '#21262d', linecolor: '#30363d', zerolinecolor: '#30363d' },
  yaxis:         { gridcolor: '#21262d', linecolor: '#30363d', zerolinecolor: '#30363d' },
  legend:        { bgcolor: 'transparent', font: { color: '#8b949e' } },
  hoverlabel:    { bgcolor: '#161b22', bordercolor: '#21262d', font: { color: '#e6edf3' } },
}

const CONFIG = {
  displayModeBar: true,
  modeBarButtonsToRemove: ['lasso2d', 'select2d', 'toImage'],
  displaylogo: false,
  responsive: true,
}

export default function Chart({ data, layout = {}, style, className }) {
  const cleanData = data.map(({ name = '', hovertemplate, ...trace }) => ({
    ...trace,
    name,
    ...(name === '' && { showlegend: false }),
    // strip hovertemplate entirely — use hoverinfo:'text' + text[] instead
  }))

  return (
    <Plot
      data={cleanData}
      layout={{ ...LAYOUT_BASE, ...layout }}
      config={CONFIG}
      style={{ width: '100%', height: '100%', minHeight: 280, ...style }}
      className={className}
      useResizeHandler
    />
  )
}
