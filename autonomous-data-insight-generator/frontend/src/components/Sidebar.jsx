import { NavLink } from 'react-router-dom'
import clsx from 'clsx'
import { useAuth } from '../hooks/useAuth'

const NAV = [
  { to: '/dashboard', icon: '▦',  label: 'Dashboard'  },
  { to: '/insights',  icon: '💡', label: 'Insights'   },
  { to: '/anomalies', icon: '⚠',  label: 'Anomalies'  },
  { to: '/explorer',  icon: '🔍', label: 'Explorer'   },
  { to: '/reports',   icon: '📄', label: 'Reports'    },
  { to: '/upload',    icon: '⬆',  label: 'Upload'     },
]

export default function Sidebar() {
  const { user, logout } = useAuth()

  return (
    <aside className="w-56 shrink-0 flex flex-col bg-surface-card border-r border-surface-border">
      {/* Logo */}
      <div className="flex items-center gap-3 px-5 py-5 border-b border-surface-border">
        <div className="w-8 h-8 rounded-lg bg-brand-600 flex items-center justify-center text-sm font-bold">
          AI
        </div>
        <div>
          <p className="text-sm font-semibold leading-tight">ADIG</p>
          <p className="text-[10px] text-surface-muted leading-tight">Data Insight Generator</p>
        </div>
      </div>

      {/* Nav */}
      <nav className="flex-1 px-3 py-4 space-y-0.5">
        {NAV.map(({ to, icon, label }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              clsx(
                'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm transition-colors duration-150',
                isActive
                  ? 'bg-brand-600/20 text-brand-400 font-medium'
                  : 'text-surface-muted hover:text-white hover:bg-surface-border/40'
              )
            }
          >
            <span className="text-base w-5 text-center">{icon}</span>
            {label}
          </NavLink>
        ))}
      </nav>

      {/* User + logout */}
      <div className="px-4 py-4 border-t border-surface-border space-y-3">
        <div className="flex items-center gap-2">
          <span className="pulse-dot" />
          <span className="text-xs text-surface-muted">Pipeline active</span>
        </div>
        {user && (
          <div className="space-y-1">
            <p className="text-xs font-medium truncate">{user.name}</p>
            <p className="text-[10px] text-surface-muted truncate">{user.email}</p>
            <button
              onClick={logout}
              className="text-xs text-surface-muted hover:text-red-400 transition-colors mt-1"
            >
              Sign out
            </button>
          </div>
        )}
      </div>
    </aside>
  )
}
