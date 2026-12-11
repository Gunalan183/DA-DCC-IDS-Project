import type { ReactNode } from 'react'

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
