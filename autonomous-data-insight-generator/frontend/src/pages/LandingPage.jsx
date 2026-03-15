import { Link } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import { usePublicStats } from '../hooks/useApi'

const FEATURES = [
  { icon: '🤖', title: 'Auto Insights',     desc: 'Rule-based engine ranks insights by impact score automatically.' },
  { icon: '⚠',  title: 'Anomaly Detection', desc: 'Dual Z-score + IQR method flags critical revenue outliers.'     },
  { icon: '📊', title: 'Live Dashboard',     desc: 'Interactive Plotly charts update the moment you upload data.'   },
  { icon: '🔍', title: 'Data Explorer',      desc: 'Search, sort and paginate every row of your real dataset.'      },
  { icon: '📄', title: 'Report History',     desc: 'Every pipeline run is saved and accessible at any time.'        },
  { icon: '☁',  title: 'AWS Ready',          desc: 'Designed for S3 + Glue + Athena production deployment.'         },
]

const STEPS = [
  { n: '01', title: 'Sign Up',       desc: 'Create your free account in seconds.'                  },
  { n: '02', title: 'Upload CSV',    desc: 'Drop your sales dataset on the Upload page.'            },
  { n: '03', title: 'Run Pipeline',  desc: 'One click — clean, analyse, detect anomalies.'          },
  { n: '04', title: 'Read Insights', desc: 'Human-readable insights ranked by business impact.'     },
]

function fmt(n) {
  if (n == null || n === 0) return '—'
  return Number(n).toLocaleString()
}

export default function LandingPage() {
  const { user }          = useAuth()
  const { data: stats }   = usePublicStats()   // real data, no auth needed

  const statTiles = [
    { v: fmt(stats?.records),   l: 'Rows Processed'     },
    { v: fmt(stats?.anomalies), l: 'Anomalies Detected' },
    { v: fmt(stats?.insights),  l: 'Auto Insights'      },
    { v: fmt(stats?.reports),   l: 'Reports Generated'  },
  ]

  return (
    <div className="min-h-screen bg-surface text-white">

      {/* Nav */}
      <nav className="flex items-center justify-between px-8 py-5 border-b border-surface-border max-w-7xl mx-auto">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-brand-600 flex items-center justify-center font-bold text-sm">AI</div>
          <span className="font-semibold text-lg">ADIG</span>
        </div>
        <div className="flex items-center gap-3">
          {user ? (
            <Link to="/dashboard" className="btn-primary text-sm">Go to Dashboard →</Link>
          ) : (
            <>
              <Link to="/login"  className="btn-ghost text-sm">Sign In</Link>
              <Link to="/signup" className="btn-primary text-sm">Get Started Free</Link>
            </>
          )}
        </div>
      </nav>

      {/* Hero */}
      <section className="max-w-5xl mx-auto px-8 pt-24 pb-20 text-center">
        <div className="inline-flex items-center gap-2 bg-brand-600/20 border border-brand-500/30
                        text-brand-400 text-xs font-medium px-4 py-1.5 rounded-full mb-8">
          <span className="pulse-dot" /> Powered by Python · PySpark · AWS
        </div>
        <h1 className="text-5xl sm:text-6xl font-bold leading-tight mb-6">
          Autonomous Data<br />
          <span className="text-brand-400">Insight Generator</span>
        </h1>
        <p className="text-lg text-surface-muted max-w-2xl mx-auto mb-10 leading-relaxed">
          Upload your sales CSV and get AI-generated insights, anomaly detection,
          and interactive dashboards — fully automated, no code required.
        </p>
        <div className="flex items-center justify-center gap-4 flex-wrap">
          <Link to={user ? '/upload' : '/signup'}
                className="btn-primary px-8 py-3 text-base font-semibold">
            {user ? 'Upload Dataset →' : 'Start for Free →'}
          </Link>
          <Link to={user ? '/dashboard' : '/login'}
                className="btn-ghost px-8 py-3 text-base border border-surface-border">
            {user ? 'View Dashboard' : 'Sign In'}
          </Link>
        </div>
      </section>

      {/* Stats bar — real numbers from the API */}
      <div className="border-y border-surface-border bg-surface-card">
        <div className="max-w-5xl mx-auto px-8 py-6 grid grid-cols-2 sm:grid-cols-4 gap-6 text-center">
          {statTiles.map(({ v, l }) => (
            <div key={l}>
              <div className="text-2xl font-bold text-brand-400">{v}</div>
              <div className="text-xs text-surface-muted mt-1">{l}</div>
            </div>
          ))}
        </div>
        {stats?.records === 0 && (
          <p className="text-center text-xs text-surface-muted pb-4">
            Stats will appear here after your first pipeline run.
          </p>
        )}
      </div>

      {/* Features */}
      <section className="max-w-6xl mx-auto px-8 py-20">
        <h2 className="text-3xl font-bold text-center mb-12">Everything you need</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {FEATURES.map(({ icon, title, desc }) => (
            <div key={title} className="card hover:border-brand-500/40 transition-colors">
              <div className="text-3xl mb-3">{icon}</div>
              <h3 className="font-semibold mb-1">{title}</h3>
              <p className="text-sm text-surface-muted leading-relaxed">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* How it works */}
      <section className="bg-surface-card border-y border-surface-border">
        <div className="max-w-5xl mx-auto px-8 py-20">
          <h2 className="text-3xl font-bold text-center mb-12">How it works</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {STEPS.map(({ n, title, desc }) => (
              <div key={n} className="text-center space-y-3">
                <div className="w-12 h-12 rounded-full bg-brand-600/20 border border-brand-500/30
                                text-brand-400 font-bold text-lg flex items-center justify-center mx-auto">
                  {n}
                </div>
                <h3 className="font-semibold">{title}</h3>
                <p className="text-sm text-surface-muted">{desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="max-w-3xl mx-auto px-8 py-24 text-center">
        <h2 className="text-3xl font-bold mb-4">Ready to analyse your data?</h2>
        <p className="text-surface-muted mb-8">
          Sign up free, upload your CSV, and get insights in seconds.
        </p>
        <Link to={user ? '/upload' : '/signup'}
              className="btn-primary px-10 py-3 text-base font-semibold">
          {user ? 'Upload a Dataset →' : 'Get Started Free →'}
        </Link>
      </section>

      {/* Footer */}
      <footer className="border-t border-surface-border text-center py-8 text-xs text-surface-muted">
        ADIG — Autonomous Data Insight Generator &nbsp;·&nbsp; Built with Python, React &amp; AWS
      </footer>
    </div>
  )
}
