import { useEffect, useMemo, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  Boxes,
  BrainCircuit,
  Crosshair,
  Database,
  GitBranch,
  ShieldAlert,
  ShieldCheck,
  Sigma,
  SlidersHorizontal,
} from 'lucide-react'
import { apiService } from '../services/api'
import type { MetricsResponse, ModelInfo } from '../types'
import { Card, CardSkeleton, PageLoader } from '../components/ui'

interface PerClass {
  precision: number
  recall: number
  'f1-score': number
  support: number
}

const tooltipStyle = {
  background: '#0b1220',
  border: '1px solid #1e293b',
  borderRadius: 8,
  fontSize: 12,
}

function MetricTile({
  label,
  value,
  sub,
  tone = 'cyan',
}: {
  label: string
  value: string
  sub?: string
  tone?: 'cyan' | 'green' | 'red' | 'violet'
}) {
  const ring = {
    cyan: 'border-violet-500/30',
    green: 'border-emerald-500/30',
    red: 'border-rose-500/30',
    violet: 'border-violet-500/30',
  }[tone]
  const text = {
    cyan: 'text-violet-300',
    green: 'text-emerald-300',
    red: 'text-rose-300',
    violet: 'text-violet-300',
  }[tone]
  return (
    <div className={`rounded-2xl border ${ring} bg-slate-900/70 p-4`}>
      <div className="text-[10px] font-medium uppercase tracking-widest text-slate-500">
        {label}
      </div>
      <div className={`mt-1.5 text-2xl font-bold tabular-nums ${text}`}>{value}</div>
      {sub && <div className="mt-1 text-[11px] text-slate-500">{sub}</div>}
    </div>
  )
}

function SpecItem({ icon: Icon, label, value }: {
  icon: React.ComponentType<{ className?: string }>
  label: string
  value: string
}) {
  return (
    <div className="flex items-start gap-3 rounded-xl border border-slate-800/70 bg-slate-950/40 p-3">
      <Icon className="mt-0.5 h-4 w-4 shrink-0 text-violet-400/80" />
      <div className="min-w-0">
        <div className="text-[10px] uppercase tracking-widest text-slate-500">{label}</div>
        <div className="mt-0.5 break-words text-xs font-medium text-slate-200">{value}</div>
      </div>
    </div>
  )
}

export default function ModelEvaluation() {
  const [info, setInfo] = useState<ModelInfo | null>(null)
  const [metrics, setMetrics] = useState<MetricsResponse | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    Promise.all([apiService.modelInfo(), apiService.modelMetrics()])
      .then(([i, m]) => {
        setInfo(i)
        setMetrics(m)
      })
      .catch((e) => setError(String(e)))
  }, [])

  const cls = metrics?.classification as
    | {
        accuracy?: number
        precision_weighted?: number
        recall_weighted?: number
        f1_weighted?: number
        per_class?: Record<string, PerClass>
      }
    | undefined
  const ood = metrics?.ood as
    | {
        auroc?: number
        auprc?: number
        threshold?: number
        known_acceptance_rate?: number
        unknown_rejection_rate?: number
        per_unknown_class?: Record<string, { n: number; rejection_rate: number }>
      }
    | undefined
  const dec = metrics?.decision as
    | {
        known_test?: { label_pct: number; abstain_pct: number; reject_pct: number }
        unknown_test?: { label_pct: number; abstain_pct: number; reject_pct: number }
        label_accuracy_on_known?: number
      }
    | undefined

  const perClassData = useMemo(
    () =>
      cls?.per_class
        ? Object.entries(cls.per_class)
            .filter(
              ([k]) =>
                !k.startsWith('macro') &&
                !k.startsWith('weighted') &&
                k !== 'accuracy',
            )
            .map(([name, v]) => ({
              name,
              precision: +(v.precision * 100).toFixed(1),
              recall: +(v.recall * 100).toFixed(1),
              f1: +(v['f1-score'] * 100).toFixed(1),
            }))
        : [],
    [cls],
  )

  const unknownRejections = useMemo(
    () =>
      ood?.per_unknown_class
        ? Object.entries(ood.per_unknown_class).map(([name, v]) => ({
            name,
            rejection: +(v.rejection_rate * 100).toFixed(1),
            n: v.n,
          }))
        : [],
    [ood],
  )
  const maxRej = Math.max(...unknownRejections.map((u) => u.rejection), 1)

  const pct = (v?: number) => (v != null ? `${(v * 100).toFixed(1)}%` : '—')
  const f4 = (v?: number) => (v != null ? v.toFixed(4) : '—')

  if (error)
    return (
      <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-rose-300">
        Failed to load model info: {error}
      </div>
    )
  if (!info || !metrics || !cls || !ood || !dec)
    return (
      <div className="space-y-6">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <CardSkeleton key={i} lines={3} />
          ))}
        </div>
        <PageLoader label="Loading model evaluation…" />
      </div>
    )

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 text-[11px] font-medium uppercase tracking-widest text-violet-400/80">
            <BrainCircuit className="h-3.5 w-3.5" /> Model artefact
          </div>
          <h1 className="mt-1 text-2xl font-bold tracking-tight">Model Evaluation</h1>
          <p className="mt-1 text-sm text-slate-500">
            Closed-set classifier · OOD detector · three-way decision engine
          </p>
        </div>
        <div className="flex items-center gap-2 text-xs text-slate-500">
          <GitBranch className="h-3.5 w-3.5" /> trained on {info.trained_on}
        </div>
      </div>

      {/* Model card */}
      <Card title="Architecture">
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <SpecItem icon={Boxes} label="Model" value={info.model_type} />
          <SpecItem icon={SlidersHorizontal} label="Input features" value={`${info.n_features} engineered`} />
          <SpecItem
            icon={Crosshair}
            label="Decision thresholds"
            value={`OOD ≥ ${info.thresholds.ood_threshold?.toFixed(3)} · Conf ≥ ${info.thresholds.confidence_threshold?.toFixed(3)}`}
          />
          <SpecItem icon={Database} label="Training data" value={info.trained_on} />
        </div>
        <div className="mt-4">
          <div className="mb-2 flex items-center gap-2 text-[10px] uppercase tracking-widest text-slate-500">
            <Sigma className="h-3 w-3" /> Known classes ({Object.keys(info.classes).length})
          </div>
          <div className="flex flex-wrap gap-2">
            {Object.entries(info.classes).map(([id, name]) => (
              <span
                key={id}
                className="rounded-full border border-violet-500/30 bg-violet-500/10 px-3 py-1 text-xs text-violet-300"
              >
                {name}
              </span>
            ))}
            <span className="rounded-full border border-slate-700 bg-slate-900 px-3 py-1 text-xs text-slate-500">
              + held-out unknowns → REJECT
            </span>
          </div>
        </div>
      </Card>

      {/* Closed-set metrics */}
      <div>
        <h2 className="mb-3 text-xs font-semibold uppercase tracking-widest text-slate-500">
          Closed-set classification
        </h2>
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          <MetricTile label="Accuracy" value={pct(cls.accuracy)} tone="cyan" />
          <MetricTile label="Precision (w)" value={pct(cls.precision_weighted)} tone="green" />
          <MetricTile label="Recall (w)" value={pct(cls.recall_weighted)} tone="green" />
          <MetricTile label="F1 (w)" value={pct(cls.f1_weighted)} tone="violet" />
        </div>
      </div>

      {/* Per-class chart */}
      <Card title="Per-Class Performance (%)">
        <ResponsiveContainer width="100%" height={280}>
          <BarChart data={perClassData} margin={{ top: 4, right: 8, left: -18, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
            <XAxis dataKey="name" tick={{ fill: '#64748b', fontSize: 10 }} tickLine={false} axisLine={false} />
            <YAxis domain={[0, 100]} tick={{ fill: '#64748b', fontSize: 10 }} tickLine={false} axisLine={false} />
            <Tooltip contentStyle={tooltipStyle} cursor={{ fill: '#1e293b55' }} />
            <Legend wrapperStyle={{ fontSize: 11 }} />
            <Bar dataKey="precision" fill="#22d3ee" radius={[4, 4, 0, 0]} maxBarSize={28} />
            <Bar dataKey="recall" fill="#34d399" radius={[4, 4, 0, 0]} maxBarSize={28} />
            <Bar dataKey="f1" fill="#a78bfa" radius={[4, 4, 0, 0]} maxBarSize={28} />
          </BarChart>
        </ResponsiveContainer>
      </Card>

      {/* OOD metrics */}
      <div>
        <h2 className="mb-3 text-xs font-semibold uppercase tracking-widest text-slate-500">
          Open-set detection
        </h2>
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          <MetricTile label="OOD AUROC" value={f4(ood.auroc)} sub="known vs unknown separation" tone="cyan" />
          <MetricTile label="OOD AUPRC" value={f4(ood.auprc)} tone="cyan" />
          <MetricTile
            label="Unknown rejection"
            value={pct(ood.unknown_rejection_rate)}
            sub="at operating threshold"
            tone="red"
          />
          <MetricTile
            label="Label accuracy"
            value={pct(dec.label_accuracy_on_known)}
            sub="among LABEL decisions"
            tone="green"
          />
        </div>
      </div>

      {/* OOD breakdowns */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <Card title="Unknown-Class Rejection">
          <div className="space-y-3">
            {unknownRejections.map((u) => (
              <div key={u.name}>
                <div className="mb-1 flex items-center justify-between text-xs">
                  <span className="flex items-center gap-1.5 text-slate-300">
                    <ShieldAlert className="h-3.5 w-3.5 text-rose-400" />
                    {u.name}
                    <span className="text-slate-600">n={u.n.toLocaleString()}</span>
                  </span>
                  <span className="font-semibold tabular-nums text-rose-300">
                    {u.rejection.toFixed(1)}%
                  </span>
                </div>
                <div className="h-2 overflow-hidden rounded-full bg-slate-800">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-rose-500 to-rose-400"
                    style={{ width: `${(u.rejection / maxRej) * 100}%` }}
                  />
                </div>
              </div>
            ))}
            {unknownRejections.length === 0 && (
              <div className="py-6 text-center text-sm text-slate-500">
                No per-class OOD metrics reported
              </div>
            )}
          </div>
        </Card>

        <Card title="Three-Way Decision Matrix">
          <div className="overflow-hidden rounded-xl border border-slate-800">
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-slate-950/60 text-[10px] uppercase tracking-widest text-slate-500">
                  <th className="px-4 py-2.5 text-left font-medium">Partition</th>
                  <th className="px-4 py-2.5 text-right font-medium text-emerald-400/80">LABEL</th>
                  <th className="px-4 py-2.5 text-right font-medium text-amber-400/80">ABSTAIN</th>
                  <th className="px-4 py-2.5 text-right font-medium text-rose-400/80">REJECT</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                <tr>
                  <td className="flex items-center gap-2 px-4 py-3 text-xs font-medium">
                    <ShieldCheck className="h-3.5 w-3.5 text-emerald-400" /> Known test
                  </td>
                  <td className="px-4 py-3 text-right text-sm tabular-nums text-emerald-300">
                    {pct(dec.known_test?.label_pct)}
                  </td>
                  <td className="px-4 py-3 text-right text-sm tabular-nums text-amber-300">
                    {pct(dec.known_test?.abstain_pct)}
                  </td>
                  <td className="px-4 py-3 text-right text-sm tabular-nums text-rose-300">
                    {pct(dec.known_test?.reject_pct)}
                  </td>
                </tr>
                <tr>
                  <td className="flex items-center gap-2 px-4 py-3 text-xs font-medium">
                    <ShieldAlert className="h-3.5 w-3.5 text-rose-400" /> Unknown test
                  </td>
                  <td className="px-4 py-3 text-right text-sm tabular-nums text-emerald-300">
                    {pct(dec.unknown_test?.label_pct)}
                  </td>
                  <td className="px-4 py-3 text-right text-sm tabular-nums text-amber-300">
                    {pct(dec.unknown_test?.abstain_pct)}
                  </td>
                  <td className="px-4 py-3 text-right text-sm tabular-nums text-rose-300">
                    {pct(dec.unknown_test?.reject_pct)}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <p className="mt-3 text-[11px] leading-relaxed text-slate-600">
            Ideal open-set behaviour: known rows concentrate in LABEL, unknown rows in
            REJECT. ABSTAIN captures the uncertain middle ground.
          </p>
        </Card>
      </div>
    </div>
  )
}
