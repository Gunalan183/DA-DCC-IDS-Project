import { useEffect, useState, type ReactNode } from 'react'
import { Shield } from 'lucide-react'

export function useCountUp(target: number, duration = 900): number {
  const [value, setValue] = useState(0)
  useEffect(() => {
    let raf = 0
    const start = performance.now()
    const tick = (now: number) => {
      const p = Math.min(1, (now - start) / duration)
      const eased = 1 - Math.pow(1 - p, 3)
      setValue(Math.round(target * eased))
      if (p < 1) raf = requestAnimationFrame(tick)
    }
    raf = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(raf)
  }, [target, duration])
  return value
}

export function PageLoader({ label = 'Loading…' }: { label?: string }) {
  return (
    <div className="flex flex-col items-center justify-center gap-5 py-24">
      <div className="relative flex h-14 w-14 items-center justify-center">
        <div className="absolute inset-0 animate-spin rounded-full border-2 border-slate-700 border-t-cyan-400 border-r-violet-400/60" />
        <div className="absolute inset-1.5 animate-spin rounded-full border border-slate-800 [animation-direction:reverse] [animation-duration:1.4s]" />
        <Shield className="h-5 w-5 text-cyan-300" />
      </div>
      <div className="text-sm text-slate-400">{label}</div>
      <div className="flex gap-1.5">
        {[0, 1, 2].map((i) => (
          <span
            key={i}
            className="h-1.5 w-1.5 animate-bounce rounded-full bg-cyan-400/70"
            style={{ animationDelay: `${i * 150}ms` }}
          />
        ))}
      </div>
    </div>
  )
}

export function CardSkeleton({ lines = 4 }: { lines?: number }) {
  return (
    <div className="animate-pulse space-y-3 rounded-xl border border-slate-800 bg-slate-900/60 p-5">
      <div className="h-3 w-1/3 rounded bg-slate-800" />
      {Array.from({ length: lines }).map((_, i) => (
        <div
          key={i}
          className="h-3 rounded bg-slate-800/70"
          style={{ width: `${85 - i * 12}%` }}
        />
      ))}
    </div>
  )
}

export function StatCard({
  label,
  value,
  sub,
  accent = 'cyan',
}: {
  label: string
  value: string | number
  sub?: string
  accent?: 'cyan' | 'green' | 'red' | 'amber'
}) {
  const colors: Record<string, string> = {
    cyan: 'border-cyan-500/30',
    green: 'border-emerald-500/30',
    red: 'border-rose-500/30',
    amber: 'border-amber-500/30',
  }
  return (
    <div className={`rounded-xl border ${colors[accent]} bg-slate-900/60 p-5`}>
      <div className="text-xs uppercase tracking-wider text-slate-400">{label}</div>
      <div className="mt-2 text-3xl font-bold">{value}</div>
      {sub && <div className="mt-1 text-xs text-slate-500">{sub}</div>}
    </div>
  )
}

export function Card({
  title,
  children,
  className = '',
}: {
  title?: string
  children: ReactNode
  className?: string
}) {
  return (
    <div className={`rounded-xl border border-slate-800 bg-slate-900/60 p-5 ${className}`}>
      {title && (
        <h3 className="mb-4 text-sm font-semibold uppercase tracking-wider text-slate-400">
          {title}
        </h3>
      )}
      {children}
    </div>
  )
}

export function DecisionBadge({ decision }: { decision: string }) {
  const styles: Record<string, string> = {
    LABEL: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30',
    ABSTAIN: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
    REJECT: 'bg-rose-500/15 text-rose-300 border-rose-500/30',
  }
  return (
    <span
      className={`inline-block rounded border px-2 py-0.5 text-xs font-semibold ${
        styles[decision] ?? 'bg-slate-700 text-slate-300'
      }`}
    >
      {decision}
    </span>
  )
}
