import { useEffect, useState } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'
import {
  Activity,
  BarChart3,
  FileUp,
  History,
  Info,
  Menu,
  Shield,
  ShieldCheck,
  X,
} from 'lucide-react'
import skillsBg from '../assets/vidios/skills-bg.webm'
import encryptionBg from '../assets/vidios/encryption-bg.webm'
import blackholeBg from '../assets/vidios/blackhole.webm'

const navItems = [
  { to: '/', label: 'Dashboard', icon: BarChart3, end: true },
  { to: '/upload', label: 'Upload Dataset', icon: FileUp },
  { to: '/results', label: 'Results', icon: Activity },
  { to: '/history', label: 'History', icon: History },
  { to: '/model', label: 'Model Evaluation', icon: Activity },
  { to: '/about', label: 'About', icon: Info },
]

function SidebarContent({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <div className="flex h-full flex-col">
      {/* Brand */}
      <div className="flex items-center gap-3 px-5 pb-8 pt-6">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-accent to-electric shadow-[0_0_28px_-6px_rgba(150,62,255,0.7)]">
          <Shield className="h-5 w-5 text-white" />
        </div>
        <div>
          <div className="text-[15px] font-bold tracking-wide text-mist">
            DA-IDCC-IDS
          </div>
          <div className="text-[10px] uppercase tracking-[0.18em] text-fog">
            Open-Set IoT Detection
          </div>
        </div>
      </div>

      {/* Nav */}
      <nav className="flex-1 space-y-1.5 px-3">
        {navItems.map(({ to, label, icon: Icon, end }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            onClick={onNavigate}
            className={({ isActive }) =>
              `group relative flex items-center gap-3 rounded-xl px-4 py-2.5 text-sm transition-all duration-200 ${
                isActive
                  ? 'bg-gradient-to-r from-accent/90 to-electric/80 font-semibold text-white shadow-[0_0_24px_-6px_rgba(150,62,255,0.8)]'
                  : 'text-fog hover:bg-white/5 hover:text-mist'
              }`
            }
          >
            <Icon className="h-[18px] w-[18px] shrink-0 transition-transform duration-200 group-hover:scale-110" />
            {label}
          </NavLink>
        ))}
      </nav>

      {/* Bottom shield card */}
      <div className="mx-3 mb-4 mt-4 overflow-hidden rounded-2xl border border-line bg-gradient-to-b from-panel-2/80 to-panel p-4">
        <div className="flex items-center gap-3">
          <div className="relative flex h-11 w-11 items-center justify-center">
            <div className="absolute inset-0 rounded-full bg-electric/20 blur-md" />
            <ShieldCheck className="relative h-6 w-6 text-cyan-neon" />
          </div>
          <div className="text-[13px] font-semibold leading-tight text-mist">
            Secure <span className="text-accent">•</span> Detect{' '}
            <span className="text-electric">•</span> Protect
          </div>
        </div>
        <p className="mt-2.5 text-[11px] leading-relaxed text-fog">
          Smart Security for a Safer Tomorrow
        </p>
      </div>
    </div>
  )
}

// Page-specific ambient video backgrounds (array = stacked top/bottom split)
const PAGE_BACKGROUNDS: Record<string, string | string[]> = {
  '/': [blackholeBg],
  '/results': skillsBg,
  '/upload': encryptionBg,
  '/model': blackholeBg,
}

export default function Layout() {
  const location = useLocation()
  const pageBg = PAGE_BACKGROUNDS[location.pathname]
  const [loading, setLoading] = useState(false)
  const [drawerOpen, setDrawerOpen] = useState(false)
  const [contentLoading, setContentLoading] = useState(false)

  // Pages can request the video background be hidden while they load
  useEffect(() => {
    const on = () => setContentLoading(true)
    const off = () => setContentLoading(false)
    window.addEventListener('da:loading', on)
    window.addEventListener('da:loaded', off)
    return () => {
      window.removeEventListener('da:loading', on)
      window.removeEventListener('da:loaded', off)
    }
  }, [])

  // Page-transition loader: brief progress bar + fade on every route change
  useEffect(() => {
    setLoading(true)
    const t = setTimeout(() => setLoading(false), 450)
    return () => clearTimeout(t)
  }, [location.pathname])

  // Close drawer on route change
  useEffect(() => {
    setDrawerOpen(false)
  }, [location.pathname])

  return (
    <div className="relative flex min-h-screen">
      {/* Ambient background: dots, blobs, waves */}
      <div className="pointer-events-none absolute inset-0 overflow-hidden" aria-hidden>
        {/* Base gradient: midnight navy → deep violet haze */}
        <div
          className="absolute inset-0"
          style={{
            background:
              'linear-gradient(180deg, #0a1030 0%, #070d28 30%, #03091f 65%, #020614 100%)',
          }}
        />
        {/* Aurora glows */}
        <div
          className="absolute inset-x-0 top-0 h-[480px]"
          style={{
            background:
              'radial-gradient(ellipse 80% 60% at 50% -10%, rgba(150,62,255,0.22) 0%, rgba(22,139,255,0.12) 40%, transparent 70%)',
          }}
        />
        <div className="dot-grid absolute inset-x-0 top-0 h-[420px] opacity-60 [mask-image:linear-gradient(to_bottom,black,transparent)]" />
        <div className="blob absolute -top-40 left-[20%] h-[26rem] w-[26rem] rounded-full bg-accent/20 blur-3xl" />
        <div className="blob absolute -right-24 top-1/4 h-96 w-96 rounded-full bg-electric/20 blur-3xl [animation-delay:-6s]" />
        <div className="blob absolute -bottom-40 left-[5%] h-[24rem] w-[24rem] rounded-full bg-fuchsia-700/15 blur-3xl [animation-delay:-12s]" />
        <div className="blob absolute right-[10%] bottom-[15%] h-72 w-72 rounded-full bg-cyan-neon/10 blur-3xl [animation-delay:-9s]" />
        <div className="wave absolute -bottom-10 left-0 h-40 w-[200%] bg-gradient-to-r from-transparent via-electric/10 to-transparent" />
        <div
          className="absolute inset-0"
          style={{
            background:
              'radial-gradient(ellipse at center, transparent 35%, rgba(2,6,20,0.65) 100%)',
          }}
        />
      </div>

      {/* Route-change progress bar */}
      {loading && (
        <div className="pointer-events-none fixed inset-x-0 top-0 z-50 h-0.5 overflow-hidden">
          <div className="top-progress h-full w-full bg-gradient-to-r from-accent via-electric to-cyan-neon" />
        </div>
      )}

      {/* Desktop sidebar */}
      <aside className="relative sticky top-0 hidden h-screen w-[245px] shrink-0 flex-col border-r border-line bg-navy/90 backdrop-blur-xl lg:flex">
        <SidebarContent />
      </aside>

      {/* Mobile drawer */}
      {drawerOpen && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <div
            className="absolute inset-0 bg-ink/70 backdrop-blur-sm"
            onClick={() => setDrawerOpen(false)}
          />
          <aside className="absolute left-0 top-0 flex h-full w-[270px] flex-col border-r border-line bg-navy/95 backdrop-blur-xl">
            <button
              onClick={() => setDrawerOpen(false)}
              className="absolute right-3 top-5 rounded-lg p-1.5 text-fog hover:bg-white/5 hover:text-mist"
              aria-label="Close menu"
            >
              <X className="h-5 w-5" />
            </button>
            <SidebarContent onNavigate={() => setDrawerOpen(false)} />
          </aside>
        </div>
      )}

      {/* Main content */}
      <div className="relative flex min-w-0 flex-1 flex-col">
        {/* Page video background (hidden while page content is loading) */}
        {pageBg && !contentLoading &&
          (Array.isArray(pageBg) ? (
            <div className="pointer-events-none absolute inset-0 flex flex-col overflow-hidden" aria-hidden>
              {pageBg.map((src, i) => (
                <div key={src} className={`relative ${i === 0 ? 'h-[45%]' : 'flex-1'}`}>
                  <video
                    src={src}
                    autoPlay
                    muted
                    loop
                    playsInline
                    className="absolute inset-0 h-full w-full object-cover object-[center_20%] opacity-60"
                  />
                  <div className="absolute inset-0 bg-gradient-to-b from-ink/45 via-ink/30 to-ink/65" />
                </div>
              ))}
            </div>
          ) : (
            <div className="pointer-events-none absolute inset-0 overflow-hidden" aria-hidden>
              <video
                key={pageBg}
                src={pageBg}
                autoPlay
                muted
                loop
                playsInline
                className="h-full w-full object-cover opacity-60"
              />
              <div className="absolute inset-0 bg-gradient-to-b from-ink/45 via-ink/30 to-ink/65" />
            </div>
          ))}

        {/* Mobile top bar */}
        <div className="sticky top-0 z-30 flex items-center gap-3 border-b border-line bg-ink/80 px-5 py-3 backdrop-blur-xl lg:hidden">
          <button
            onClick={() => setDrawerOpen(true)}
            className="rounded-lg p-2 text-fog hover:bg-white/5 hover:text-mist"
            aria-label="Open menu"
          >
            <Menu className="h-5 w-5" />
          </button>
          <div className="flex items-center gap-2">
            <Shield className="h-4 w-4 text-accent" />
            <span className="text-sm font-bold">DA-IDCC-IDS</span>
          </div>
        </div>

        <main className="flex-1 overflow-y-auto px-5 py-8 sm:px-8 lg:px-9">
          <div key={location.pathname} className="page-enter relative z-10 mx-auto max-w-[1400px]">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  )
}
