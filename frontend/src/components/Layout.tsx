import { NavLink, Outlet } from 'react-router-dom'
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
  { to: '/history', label: 'History', icon: History },
  { to: '/model', label: 'Model Evaluation', icon: Activity },
  { to: '/about', label: 'About', icon: Info },
]

export default function Layout() {
  return (
    <div className="flex min-h-screen">
      {/* Sidebar */}
      <aside className="w-60 shrink-0 border-r border-slate-800 bg-slate-900/60 p-4">
        <div className="mb-8 flex items-center gap-2 px-2">
          <Shield className="h-6 w-6 text-cyan-400" />
          <div>
            <div className="text-sm font-bold tracking-wide">DA-DCC-IDS</div>
            <div className="text-[10px] text-slate-500">
              Open-Set IoT Intrusion Detection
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
                `flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition-colors ${
                  isActive
                    ? 'bg-cyan-500/10 text-cyan-300'
                    : 'text-slate-400 hover:bg-slate-800 hover:text-slate-200'
                }`
              }
            >
              <Icon className="h-4 w-4" />
              {label}
            </NavLink>
          ))}
        </nav>

        <div className="mt-8 rounded-lg border border-amber-500/20 bg-amber-500/5 p-3 text-[11px] text-amber-200/80">
          <div className="mb-1 flex items-center gap-1 font-semibold">
            <AlertTriangle className="h-3 w-3" /> Research Prototype
          </div>
          Three-way decisions: LABEL / ABSTAIN / REJECT
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 overflow-y-auto p-8">
        <Outlet />
      </main>
    </div>
  )
}
