import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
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
  ChevronRight,
  HelpCircle,
  Radio,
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
  LABEL: '#10d9a0',
  ABSTAIN: '#ffb000',
  REJECT: '#ff416c',
}

const DECISION_BAR: Record<string, string> = {
  LABEL: 'from-mint to-emerald-400',
  ABSTAIN: 'from-amber-neon to-yellow-400',
  REJECT: 'from-pink-neon to-rose-400',
}

const BAR_GRADIENT =
  'linear-gradient(90deg, #963eff 0%, #168bff 55%, #22d3ee 100%)'

const TIME_RANGES = [
  { label: '7 days', value: 7 },
  { label: '30 days', value: 30 },
  { label: '90 days', value: 90 },
]

const tooltipStyle = {
  background: '#0b1535',
  border: '1px solid rgba(105,125,255,0.35)',
  borderRadius: 10,
  fontSize: 12,
  boxShadow: '0 12px 40px rgba(0,0,0,0.6)',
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
  tone: 'purple' | 'green' | 'amber' | 'pink'
}) {
  const tones = {
    purple: {
      ring: 'border-accent/40',
      text: 'text-accent',
      chip: 'from-accent/25 to-electric/10 text-violet-200',
      bar: 'bg-gradient-to-r from-accent to-electric',
      glow: 'hover:shadow-[0_0_50px_-14px_rgba(150,62,255,0.55)]',
      pct: 'text-violet-300/80',
    },
    green: {
      ring: 'border-mint/40',
      text: 'text-mint',
      chip: 'from-mint/25 to-emerald-400/10 text-mint',
      bar: 'bg-gradient-to-r from-mint to-emerald-400',
      glow: 'hover:shadow-[0_0_50px_-14px_rgba(16,217,160,0.45)]',
      pct: 'text-mint/80',
    },
    amber: {
      ring: 'border-amber-neon/40',
      text: 'text-amber-neon',
      chip: 'from-amber-neon/25 to-yellow-400/10 text-amber-neon',
      bar: 'bg-gradient-to-r from-amber-neon to-yellow-400',
      glow: 'hover:shadow-[0_0_50px_-14px_rgba(255,176,0,0.45)]',
      pct: 'text-amber-neon/80',
    },
    pink: {
      ring: 'border-pink-neon/40',
      text: 'text-pink-neon',
      chip: 'from-pink-neon/25 to-rose-500/10 text-pink-neon',
      bar: 'bg-gradient-to-r from-pink-neon to-rose-400',
      glow: 'hover:shadow-[0_0_50px_-14px_rgba(255,65,108,0.45)]',
      pct: 'text-pink-neon/80',
    },
  }[tone]
  const display = useCountUp(value)
  return (
    <div
      className={`group relative overflow-hidden rounded-2xl border ${tones.ring} bg-gradient-to-b from-panel-2/60 to-panel p-5 shadow-[0_16px_50px_-24px_rgba(2,6,23,0.9)] backdrop-blur-xl transition-all duration-300 hover:-translate-y-0.5 ${tones.glow}`}
    >
      <div
        className="pointer-events-none absolute inset-x-10 top-0 h-px bg-gradient-to-r from-transparent via-white/40 to-transparent opacity-60"
      />
      <div className="flex items-start justify-between">
        <div>
          <div className="text-[11px] font-semibold uppercase tracking-[0.14em] text-fog">
            {label}
          </div>
          <div className="mt-2.5 text-[32px] font-bold leading-none tabular-nums tracking-tight">
            {display.toLocaleString()}
          </div>
          <div className={`mt-1.5 text-[11px] ${tones.pct}`}>
            {pct.toFixed(2)}% of decisions
          </div>
        </div>
        <div
          className={`flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br ${tones.chip} shadow-inner`}
        >
          <Icon className="h-5 w-5" />
        </div>
      </div>
      <div className="mt-4 h-1.5 w-full overflow-hidden rounded-full bg-white/5">
        <div
          className={`h-full rounded-full ${tones.bar} transition-all duration-1000`}
          style={{ width: `${Math.min(100, pct)}%` }}
        />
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
  const [days, setDays] = useState(30)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    window.dispatchEvent(new Event('da:loading'))
    Promise.all([
      apiService.dashboardSummary(),
      apiService.attackDistribution(),
      apiService.decisionDistribution(),
      apiService.history({ page: 1, page_size: 8 }),
      apiService.health(),
      apiService.modelInfo(),
    ])
      .then(([s, a, d, h, hl, mi]) => {
        setSummary(s)
        setAttacks(a)
        setDecisions(d)
        setRecent(h)
        setHealth(hl)
        setModel(mi)
      })
      .catch((e) => setError(String(e)))
      .finally(() => window.dispatchEvent(new Event('da:loaded')))
  }, [])

  useEffect(() => {
    apiService.timeline(days).then(setTimeline).catch(() => setTimeline([]))
  }, [days])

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
    () => [...attacks].sort((a, b) => b.count - a.count).slice(0, 7),
    [attacks],
  )
  const maxAttack = topAttacks[0]?.count ?? 1

  const decisionLegend = useMemo(
    () =>
      ['LABEL', 'ABSTAIN', 'REJECT']
        .map((name) => {
          const item = decisions.find((d) => d.name === name)
          const count = item?.count ?? 0
          const pct = stats ? (count / stats.totalDec) * 100 : 0
          return { name, count, pct }
        })
        .filter((d) => d.count > 0 || stats),
    [decisions, stats],
  )

  if (error)
    return (
      <div className="rounded-2xl border border-pink-neon/30 bg-pink-neon/10 p-4 text-pink-neon">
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
          <div className="flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.18em] text-electric">
            <span className="glow-pulse h-1.5 w-1.5 rounded-full bg-mint" />
            Live operations
          </div>
          <h1 className="mt-1.5 bg-gradient-to-r from-mist via-violet-200 to-accent bg-clip-text text-[28px] font-bold leading-tight tracking-tight text-transparent">
            Detection Overview
          </h1>
          <p className="mt-1.5 text-sm text-fog">
            Three-way open-set decisions across {summary.total_datasets} dataset
            {summary.total_datasets === 1 ? '' : 's'} ·{' '}
            {summary.total_predictions.toLocaleString()} flows scored
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <span
            className={`flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-medium ${
              health?.model_loaded
                ? 'border-mint/40 bg-mint/10 text-mint'
                : 'border-pink-neon/40 bg-pink-neon/10 text-pink-neon'
            }`}
          >
            <span
              className={`glow-pulse h-1.5 w-1.5 rounded-full ${
                health?.model_loaded ? 'bg-mint' : 'bg-pink-neon'
              }`}
            />
            {health?.model_loaded ? 'Models Online' : 'Models Offline'}
          </span>
          {model && (
            <span className="hidden rounded-full border border-line bg-panel px-3 py-1.5 text-xs text-fog sm:block">
              {model.model_type} · {model.n_features} features
            </span>
          )}
          <div className="relative">
            <select
              value={days}
              onChange={(e) => setDays(Number(e.target.value))}
              className="appearance-none rounded-full border border-line bg-panel py-1.5 pl-4 pr-8 text-xs text-mist outline-none transition-colors hover:border-electric/50 focus:border-accent/60"
            >
              {TIME_RANGES.map((r) => (
                <option key={r.value} value={r.value} className="bg-panel">
                  {r.label}
                </option>
              ))}
            </select>
            <ChevronRight className="pointer-events-none absolute right-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 rotate-90 text-fog" />
          </div>
        </div>
      </div>

      {/* KPI row */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard
          label="Total Scored"
          value={summary.total_predictions}
          pct={100}
          icon={Activity}
          tone="purple"
        />
        <KpiCard label="LABEL" value={stats.label} pct={stats.pLabel} icon={ShieldCheck} tone="green" />
        <KpiCard label="ABSTAIN" value={stats.abstain} pct={stats.pAbstain} icon={HelpCircle} tone="amber" />
        <KpiCard label="REJECT" value={stats.reject} pct={stats.pReject} icon={ShieldAlert} tone="pink" />
      </div>

      {/* Middle: decision mix + top attacks */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-5">
        <Card title="Decision Mix" className="xl:col-span-2">
          <div className="flex flex-col items-center">
            <div className="relative">
              <ResponsiveContainer width={240} height={240}>
                <PieChart>
                  <Pie
                    data={decisionLegend.map((d) => ({ name: d.name, value: d.count }))}
                    dataKey="value"
                    nameKey="name"
                    innerRadius={74}
                    outerRadius={102}
                    paddingAngle={5}
                    cornerRadius={6}
                    strokeWidth={0}
                    isAnimationActive
                  >
                    {decisionLegend.map((d) => (
                      <Cell key={d.name} fill={DECISION_COLORS[d.name] ?? '#334155'} />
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
                <span className="text-[26px] font-bold tabular-nums leading-none">
                  {animatedTotal.toLocaleString()}
                </span>
                <span className="mt-1 text-[10px] uppercase tracking-[0.16em] text-fog">
                  decisions
                </span>
              </div>
            </div>
            <div className="mt-4 w-full space-y-2">
              {decisionLegend.map((d) => (
                <div
                  key={d.name}
                  className="flex items-center justify-between rounded-lg border border-line/60 bg-panel-2/40 px-3.5 py-2"
                >
                  <span className="flex items-center gap-2.5 text-xs text-fog">
                    <span
                      className="h-2.5 w-2.5 rounded-sm"
                      style={{ background: DECISION_COLORS[d.name] }}
                    />
                    {d.name}
                  </span>
                  <span className="text-xs tabular-nums text-mist">
                    {d.count.toLocaleString()}
                    <span className="ml-2 text-fog">{d.pct.toFixed(1)}%</span>
                  </span>
                </div>
              ))}
            </div>
          </div>
        </Card>

        <Card
          title="Top Attack Classes"
          className="xl:col-span-3"
          action={
            <Link
              to="/history"
              className="flex items-center gap-1 text-[11px] font-medium text-electric transition-colors hover:text-cyan-neon"
            >
              View All <ChevronRight className="h-3 w-3" />
            </Link>
          }
        >
          <div className="space-y-3.5">
            {topAttacks.map((a) => (
              <div key={a.name} className="group">
                <div className="mb-1.5 flex items-center justify-between text-xs">
                  <span className="font-medium capitalize text-fog transition-colors group-hover:text-mist">
                    {a.name}
                  </span>
                  <span className="tabular-nums text-mist">
                    {a.count.toLocaleString()}
                  </span>
                </div>
                <div className="h-2 w-full overflow-hidden rounded-full bg-white/5">
                  <div
                    className="h-full rounded-full transition-all duration-700"
                    style={{
                      width: `${(a.count / maxAttack) * 100}%`,
                      background: BAR_GRADIENT,
                      boxShadow: '0 0 12px rgba(22,139,255,0.45)',
                    }}
                  />
                </div>
              </div>
            ))}
            {topAttacks.length === 0 && (
              <div className="py-10 text-center text-sm text-fog">No predictions yet</div>
            )}
          </div>
        </Card>
      </div>

      {/* Bottom: scoring volume + recent decisions */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-3">
        <Card
          title={`Scoring Volume — last ${days} days`}
          className="flex h-full flex-col xl:col-span-2"
        >
          <div className="min-h-[260px] flex-1">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={timeline} margin={{ top: 8, right: 12, left: -14, bottom: 0 }}>
              <defs>
                <linearGradient id="vol" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#963eff" stopOpacity={0.4} />
                  <stop offset="55%" stopColor="#168bff" stopOpacity={0.18} />
                  <stop offset="100%" stopColor="#22d3ee" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 6" stroke="rgba(105,125,255,0.12)" vertical={false} />
              <XAxis
                dataKey="date"
                tick={{ fill: '#64748b', fontSize: 10 }}
                tickLine={false}
                axisLine={false}
                minTickGap={40}
              />
              <YAxis
                tick={{ fill: '#64748b', fontSize: 10 }}
                tickLine={false}
                axisLine={false}
                allowDecimals={false}
              />
              <Tooltip
                contentStyle={tooltipStyle}
                labelStyle={{ color: '#94a3c3' }}
              />
              <Area
                type="monotone"
                dataKey="count"
                stroke="#a855f7"
                strokeWidth={2.5}
                fill="url(#vol)"
                dot={{ r: 3, fill: '#22d3ee', strokeWidth: 0 }}
                activeDot={{ r: 5, fill: '#22d3ee', stroke: '#963eff', strokeWidth: 2 }}
              />
            </AreaChart>
          </ResponsiveContainer>
          </div>
        </Card>

        <Card
          title="Recent Decisions"
          className="xl:col-span-1"
          action={
            <Link
              to="/history"
              className="flex items-center gap-1 text-[11px] font-medium text-electric transition-colors hover:text-cyan-neon"
            >
              View All <ChevronRight className="h-3 w-3" />
            </Link>
          }
        >
          <div className="space-y-2.5">
            {(recent?.items ?? []).map((r) => {
              const bar = DECISION_BAR[r.decision ?? ''] ?? 'from-slate-500 to-slate-400'
              return (
                <div
                  key={r.id}
                  className="flex items-stretch gap-3 rounded-xl border border-line/60 bg-panel-2/40 p-3 transition-colors hover:border-electric/30"
                >
                  <div className={`w-1 shrink-0 rounded-full bg-gradient-to-b ${bar}`} />
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center justify-between gap-2">
                      <span className="truncate text-[13px] font-medium capitalize">
                        {r.attack_name ?? '—'}
                      </span>
                      {r.decision && <DecisionBadge decision={r.decision} />}
                    </div>
                    <div className="mt-1.5 flex items-center gap-2 text-[10px] text-fog">
                      <span className="font-mono">{r.src_ip ?? '—'}</span>
                      <span className="text-fog/50">·</span>
                      <span>{new Date(r.timestamp).toLocaleString()}</span>
                    </div>
                  </div>
                  <div className="shrink-0 text-right">
                    <div className="text-xs font-semibold tabular-nums text-mist">
                      {r.confidence != null ? `${(r.confidence * 100).toFixed(0)}%` : '—'}
                    </div>
                    <div className="text-[10px] text-fog">
                      OOD {r.ood_score != null ? r.ood_score.toFixed(2) : '—'}
                    </div>
                  </div>
                </div>
              )
            })}
            {(recent?.items.length ?? 0) === 0 && (
              <div className="py-10 text-center text-sm text-fog">No predictions yet</div>
            )}
          </div>
        </Card>
      </div>
    </div>
  )
}
