import { useEffect, useState } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'
import {
  Activity,
  AlertTriangle,
  BarChart3,
  FileUp,
  History,
  Info,
  Shield,
} from 'lucide-react'

const navItems = [
  { to: '/', label: 'Dashboard', icon: BarChart3, end: true },
  { to: '/upload', label: 'Upload Dataset', icon: FileUp },
  { to: '/results', label: 'Results', icon: Activity },
  { to: '/history', label: 'History', icon: History },
  { to: '/model', label: 'Model Evaluation', icon: Activity },
  { to: '/about', label: 'About', icon: Info },
]

export default function Layout() {
  const location = useLocation()
  const [loading, setLoading] = useState(false)

  // Page-transition loader: brief progress bar + fade on every route change
  useEffect(() => {
    setLoading(true)
    const t = setTimeout(() => setLoading(false), 450)
    return () => clearTimeout(t)
  }, [location.pathname])

  return (
    <div className="flex min-h-screen">
      {/* Route-change progress bar */}
      {loading && (
        <div className="pointer-events-none fixed inset-x-0 top-0 z-50 h-0.5 overflow-hidden">
          <div className="top-progress h-full w-full bg-gradient-to-r from-cyan-400 via-sky-400 to-violet-400" />
        </div>
      )}

      {/* Sidebar */}
      <aside className="flex w-60 shrink-0 flex-col border-r border-slate-800/80 bg-slate-900/60 p-4">
        <div className="mb-8 flex items-center gap-2.5 px-2">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-cyan-500/30 to-violet-500/20 text-cyan-300">
            <Shield className="h-5 w-5" />
          </div>
          <div>
            <div className="text-sm font-bold tracking-wide">DA-DCC-IDS</div>
            <div className="text-[10px] text-slate-500">
              Open-Set IoT Detection
            </div>
          </div>
        </div>

        <nav className="space-y-1">
          {navItems.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                `group flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition-colors ${
                  isActive
                    ? 'bg-cyan-500/10 font-medium text-cyan-300'
                    : 'text-slate-400 hover:bg-slate-800/70 hover:text-slate-200'
                }`
              }
            >
              <Icon className="h-4 w-4 transition-colors group-hover:text-cyan-300" />
              {label}
            </NavLink>
          ))}
        </nav>

        <div className="mt-auto rounded-lg border border-amber-500/20 bg-amber-500/5 p-3 text-[11px] leading-relaxed text-amber-200/80">
          <div className="mb-1 flex items-center gap-1 font-semibold">
            <AlertTriangle className="h-3 w-3" /> Research Prototype
          </div>
          Three-way decisions: LABEL / ABSTAIN / REJECT
        </div>
      </aside>

      {/* Main content — remounts per route for the enter animation */}
      <main className="flex-1 overflow-y-auto p-8">
        <div key={location.pathname} className="page-enter mx-auto max-w-[1400px]">
          <Outlet />
        </div>
      </main>
    </div>
  )
}
