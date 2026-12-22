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
        <div className="absolute inset-0 animate-spin rounded-full border-2 border-panel-2 border-t-accent border-r-electric/60" />
        <div className="absolute inset-1.5 animate-spin rounded-full border border-panel-2/60 [animation-direction:reverse] [animation-duration:1.4s]" />
        <Shield className="h-5 w-5 text-violet-300" />
      </div>
      <div className="text-sm text-fog">{label}</div>
      <div className="flex gap-1.5">
        {[0, 1, 2].map((i) => (
          <span
            key={i}
            className="h-1.5 w-1.5 animate-bounce rounded-full bg-accent/70"
            style={{ animationDelay: `${i * 150}ms` }}
          />
        ))}
      </div>
    </div>
  )
}

export function CardSkeleton({ lines = 4 }: { lines?: number }) {
  return (
    <div className="animate-pulse space-y-3 rounded-2xl border border-line bg-panel p-5">
      <div className="h-3 w-1/3 rounded bg-panel-2" />
      {Array.from({ length: lines }).map((_, i) => (
        <div
          key={i}
          className="h-3 rounded bg-panel-2/70"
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
    cyan: 'border-electric/40',
    green: 'border-mint/40',
    red: 'border-pink-neon/40',
    amber: 'border-amber-neon/40',
  }
  return (
    <div className={`rounded-2xl border ${colors[accent]} bg-panel p-5`}>
      <div className="text-xs uppercase tracking-wider text-fog">{label}</div>
      <div className="mt-2 text-3xl font-bold">{value}</div>
      {sub && <div className="mt-1 text-xs text-fog/70">{sub}</div>}
    </div>
  )
}

export function Card({
  title,
  children,
  className = '',
  action,
}: {
  title?: string
  children: ReactNode
  className?: string
  action?: ReactNode
}) {
  return (
    <div
      className={`rounded-2xl border border-line bg-panel/70 p-5 shadow-[0_16px_50px_-24px_rgba(2,6,23,0.9)] backdrop-blur-2xl transition-colors hover:border-electric/30 ${className}`}
    >
      {(title || action) && (
        <div className="mb-4 flex items-center justify-between">
          {title && (
            <h3 className="text-[11px] font-semibold uppercase tracking-widest text-fog">
              {title}
            </h3>
          )}
          {action}
        </div>
      )}
      {children}
    </div>
  )
}

export function DecisionBadge({ decision }: { decision: string }) {
  const styles: Record<string, string> = {
    LABEL: 'bg-mint/15 text-mint border-mint/40',
    ABSTAIN: 'bg-amber-neon/15 text-amber-neon border-amber-neon/40',
    REJECT: 'bg-pink-neon/15 text-pink-neon border-pink-neon/40',
  }
  return (
    <span
      className={`inline-block rounded-md border px-2 py-0.5 text-[11px] font-semibold tracking-wide ${
        styles[decision] ?? 'bg-panel-2 text-fog'
      }`}
    >
      {decision}
    </span>
  )
}
