import { useEffect, useMemo, useState } from 'react'
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  Activity,
  ArrowDownRight,
  ArrowUpRight,
  Database,
  HelpCircle,
  Radio,
  Shield,
  ShieldAlert,
  ShieldCheck,
} from 'lucide-react'
import { apiService } from '../services/api'
import type {
  DashboardSummary,
  DistributionItem,
  HealthResponse,
  HistoryResponse,
  ModelInfo,
  TimelineItem,
} from '../types'
import { Card, CardSkeleton, DecisionBadge, PageLoader, useCountUp } from '../components/ui'

const DECISION_COLORS: Record<string, string> = {
  LABEL: '#34d399',
  ABSTAIN: '#fbbf24',
  REJECT: '#fb7185',
}

const BAR_COLORS = ['#22d3ee', '#818cf8', '#34d399', '#fbbf24', '#fb7185', '#a78bfa']

const tooltipStyle = {
  background: '#0b1220',
  border: '1px solid #1e293b',
  borderRadius: 8,
  fontSize: 12,
}

function KpiCard({
  label,
  value,
  pct,
  icon: Icon,
  tone,
}: {
  label: string
  value: number
  pct: number
  icon: React.ComponentType<{ className?: string }>
  tone: 'green' | 'amber' | 'rose' | 'cyan'
}) {
  const tones = {
    green: { text: 'text-emerald-300', bar: 'bg-emerald-400', ring: 'border-emerald-500/30' },
    amber: { text: 'text-amber-300', bar: 'bg-amber-400', ring: 'border-amber-500/30' },
    rose: { text: 'text-rose-300', bar: 'bg-rose-400', ring: 'border-rose-500/30' },
    cyan: { text: 'text-cyan-300', bar: 'bg-cyan-400', ring: 'border-cyan-500/30' },
  }[tone]
  const display = useCountUp(value)
  return (
    <div className={`rounded-2xl border ${tones.ring} bg-slate-900/70 p-5 backdrop-blur`}>
      <div className="flex items-center justify-between">
        <span className="text-[11px] font-medium uppercase tracking-widest text-slate-500">
          {label}
        </span>
        <Icon className={`h-4 w-4 ${tones.text}`} />
      </div>
      <div className="mt-3 text-3xl font-bold tabular-nums">{display.toLocaleString()}</div>
      <div className="mt-3">
        <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
          <div
            className={`h-full rounded-full ${tones.bar} transition-all`}
            style={{ width: `${Math.min(100, pct)}%` }}
          />
        </div>
        <div className="mt-1.5 flex items-center justify-between text-[11px] text-slate-500">
          <span>{pct.toFixed(1)}% of decisions</span>
        </div>
      </div>
    </div>
  )
}

export default function Dashboard() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null)
  const [attacks, setAttacks] = useState<DistributionItem[]>([])
  const [decisions, setDecisions] = useState<DistributionItem[]>([])
  const [timeline, setTimeline] = useState<TimelineItem[]>([])
  const [recent, setRecent] = useState<HistoryResponse | null>(null)
  const [health, setHealth] = useState<HealthResponse | null>(null)
  const [model, setModel] = useState<ModelInfo | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    Promise.all([
      apiService.dashboardSummary(),
      apiService.attackDistribution(),
      apiService.decisionDistribution(),
      apiService.timeline(30),
      apiService.history({ page: 1, page_size: 8 }),
      apiService.health(),
      apiService.modelInfo(),
    ])
      .then(([s, a, d, t, h, hl, mi]) => {
        setSummary(s)
        setAttacks(a)
        setDecisions(d)
        setTimeline(t)
        setRecent(h)
        setHealth(hl)
        setModel(mi)
      })
      .catch((e) => setError(String(e)))
  }, [])

  const stats = useMemo(() => {
    if (!summary) return null
    const dc = summary.decision_counts
    const total = Object.values(dc).reduce((a, b) => a + b, 0) || 1
    const pct = (k: string) => ((dc[k] ?? 0) / total) * 100
    return {
      totalDec: total,
      label: dc.LABEL ?? 0,
      abstain: dc.ABSTAIN ?? 0,
      reject: dc.REJECT ?? 0,
      pLabel: pct('LABEL'),
      pAbstain: pct('ABSTAIN'),
      pReject: pct('REJECT'),
    }
  }, [summary])

  const animatedTotal = useCountUp(stats?.totalDec ?? 0)

  const topAttacks = useMemo(
    () => [...attacks].sort((a, b) => b.count - a.count).slice(0, 8),
    [attacks],
  )
  const maxAttack = topAttacks[0]?.count ?? 1

  if (error)
    return (
      <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-rose-300">
        Failed to load dashboard: {error}
      </div>
    )
  if (!summary || !stats)
    return (
      <div className="space-y-6">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <CardSkeleton key={i} lines={3} />
          ))}
        </div>
        <PageLoader label="Loading dashboard…" />
      </div>
    )

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 text-[11px] font-medium uppercase tracking-widest text-cyan-400/80">
            <Radio className="h-3.5 w-3.5" /> Live operations
          </div>
          <h1 className="mt-1 text-2xl font-bold tracking-tight">Detection Overview</h1>
          <p className="mt-1 text-sm text-slate-500">
            Three-way open-set decisions across {summary.total_datasets} dataset
            {summary.total_datasets === 1 ? '' : 's'} · {summary.total_predictions.toLocaleString()} flows scored
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span
            className={`flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium ${
              health?.model_loaded
                ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300'
                : 'border-rose-500/30 bg-rose-500/10 text-rose-300'
            }`}
          >
            <span className={`h-1.5 w-1.5 rounded-full ${health?.model_loaded ? 'bg-emerald-400' : 'bg-rose-400'}`} />
            {health?.model_loaded ? 'Models online' : 'Models offline'}
          </span>
          {model && (
            <span className="rounded-full border border-slate-700 bg-slate-900 px-3 py-1 text-xs text-slate-400">
              {model.model_type} · {model.n_features} features
            </span>
          )}
        </div>
      </div>

      {/* KPI row */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard
          label="Total Scored"
          value={summary.total_predictions}
          pct={100}
          icon={Activity}
          tone="cyan"
        />
        <KpiCard label="LABEL" value={stats.label} pct={stats.pLabel} icon={ShieldCheck} tone="green" />
        <KpiCard label="ABSTAIN" value={stats.abstain} pct={stats.pAbstain} icon={HelpCircle} tone="amber" />
        <KpiCard label="REJECT" value={stats.reject} pct={stats.pReject} icon={ShieldAlert} tone="rose" />
      </div>

      {/* Decision mix + attacks */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-5">
        <Card title="Decision Mix" className="xl:col-span-2">
          {/* Legend — always visible above the chart */}
          <div className="mb-3 flex flex-wrap justify-center gap-2">
            {decisions.map((d) => (
              <span
                key={d.name}
                className="flex items-center gap-1.5 rounded-full border border-slate-800 bg-slate-950/60 px-3 py-1 text-xs text-slate-300"
              >
                <span
                  className="h-2 w-2 rounded-full"
                  style={{ background: DECISION_COLORS[d.name] ?? '#64748b' }}
                />
                {d.name}
                <span className="font-semibold tabular-nums text-slate-100">
                  {d.count.toLocaleString()}
                </span>
              </span>
            ))}
          </div>
          <div className="relative">
            <ResponsiveContainer width="100%" height={230}>
              <PieChart>
                <Pie
                  data={decisions.map((d) => ({ name: d.name, value: d.count }))}
                  dataKey="value"
                  nameKey="name"
                  innerRadius={62}
                  outerRadius={92}
                  paddingAngle={4}
                  strokeWidth={0}
                >
                  {decisions.map((d) => (
                    <Cell key={d.name} fill={DECISION_COLORS[d.name] ?? '#64748b'} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={tooltipStyle}
                  formatter={(v: number, name: string) => [
                    `${v.toLocaleString()} (${((v / stats.totalDec) * 100).toFixed(1)}%)`,
                    name,
                  ]}
                />
              </PieChart>
            </ResponsiveContainer>
            <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
              <span className="text-2xl font-bold tabular-nums">{animatedTotal.toLocaleString()}</span>
              <span className="text-[10px] uppercase tracking-widest text-slate-500">decisions</span>
            </div>
          </div>
        </Card>

        <Card title="Top Attack Classes" className="xl:col-span-3">
          <div className="space-y-2.5">
            {topAttacks.map((a, i) => (
              <div key={a.name} className="flex items-center gap-3">
                <span className="w-24 truncate text-xs text-slate-400">{a.name}</span>
                <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-800">
                  <div
                    className="h-full rounded-full"
                    style={{
                      width: `${(a.count / maxAttack) * 100}%`,
                      background: BAR_COLORS[i % BAR_COLORS.length],
                    }}
                  />
                </div>
                <span className="w-16 text-right text-xs tabular-nums text-slate-400">
                  {a.count.toLocaleString()}
                </span>
              </div>
            ))}
            {topAttacks.length === 0 && (
              <div className="py-8 text-center text-sm text-slate-500">No predictions yet</div>
            )}
          </div>
        </Card>
      </div>

      {/* Timeline + recent activity */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-3">
        <Card title="Scoring Volume — last 30 days" className="xl:col-span-2">
          <ResponsiveContainer width="100%" height={220}>
            <AreaChart data={timeline} margin={{ top: 4, right: 8, left: -18, bottom: 0 }}>
              <defs>
                <linearGradient id="vol" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#22d3ee" stopOpacity={0.35} />
                  <stop offset="100%" stopColor="#22d3ee" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
              <XAxis dataKey="date" tick={{ fill: '#64748b', fontSize: 10 }} tickLine={false} axisLine={false} />
              <YAxis tick={{ fill: '#64748b', fontSize: 10 }} tickLine={false} axisLine={false} allowDecimals={false} />
              <Tooltip contentStyle={tooltipStyle} />
              <Area type="monotone" dataKey="count" stroke="#22d3ee" strokeWidth={2} fill="url(#vol)" />
            </AreaChart>
          </ResponsiveContainer>
        </Card>

        <Card title="Recent Decisions" className="xl:col-span-1">
          <div className="space-y-2">
            {(recent?.items ?? []).map((r) => (
              <div
                key={r.id}
                className="flex items-center justify-between gap-2 rounded-lg border border-slate-800/70 bg-slate-950/40 px-3 py-2"
              >
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="truncate text-xs font-medium">{r.attack_name ?? '—'}</span>
                    {r.decision && <DecisionBadge decision={r.decision} />}
                  </div>
                  <div className="mt-0.5 flex items-center gap-2 text-[10px] text-slate-500">
                    <span className="font-mono">{r.src_ip ?? '—'}</span>
                    <span>·</span>
                    <span>{new Date(r.timestamp).toLocaleTimeString()}</span>
                  </div>
                </div>
                <div className="text-right">
                  <div className="text-xs tabular-nums text-slate-300">
                    {r.confidence != null ? `${(r.confidence * 100).toFixed(0)}%` : '—'}
                  </div>
                  <div className="text-[10px] text-slate-500">
                    OOD {r.ood_score != null ? r.ood_score.toFixed(2) : '—'}
                  </div>
                </div>
              </div>
            ))}
            {(recent?.items.length ?? 0) === 0 && (
              <div className="py-8 text-center text-sm text-slate-500">No predictions yet</div>
            )}
          </div>
        </Card>
      </div>

      {/* Trust strip */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        {[
          {
            icon: Shield,
            title: 'Open-set aware',
            body: 'Unseen attacks are REJECTed instead of forced into a known class.',
          },
          {
            icon: ArrowUpRight,
            title: 'Calibrated confidence',
            body: 'Two-temperature scaling keeps LABEL/ABSTAIN thresholds honest.',
          },
          {
            icon: Database,
            title: 'Full audit trail',
            body: 'Every decision stores its 7 OOD signal scores for review.',
          },
        ].map(({ icon: Icon, title, body }) => (
          <div
            key={title}
            className="flex gap-3 rounded-2xl border border-slate-800 bg-slate-900/50 p-4"
          >
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-cyan-500/10 text-cyan-300">
              <Icon className="h-4 w-4" />
            </div>
            <div>
              <div className="text-sm font-semibold">{title}</div>
              <div className="mt-0.5 text-xs leading-relaxed text-slate-500">{body}</div>
            </div>
          </div>
        ))}
      </div>

      <div className="flex items-center gap-4 text-[11px] text-slate-600">
        <span className="flex items-center gap-1">
          <ArrowDownRight className="h-3 w-3" /> prototype metrics in reports/research_metrics.json
        </span>
      </div>
    </div>
  )
}
