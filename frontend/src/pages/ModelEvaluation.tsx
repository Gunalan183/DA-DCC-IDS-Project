import { useEffect, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { apiService } from '../services/api'
import type { MetricsResponse, ModelInfo } from '../types'
import { Card, StatCard } from '../components/ui'

interface PerClass {
  precision: number
  recall: number
  'f1-score': number
  support: number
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

  if (error) return <div className="text-rose-400">Failed to load: {error}</div>
  if (!info || !metrics) return <div className="text-slate-400">Loading…</div>

  const cls = metrics.classification as {
    accuracy?: number
    precision_weighted?: number
    recall_weighted?: number
    f1_weighted?: number
    per_class?: Record<string, PerClass>
  }
  const ood = metrics.ood as {
    auroc?: number
    auprc?: number
    threshold?: number
    known_acceptance_rate?: number
    unknown_rejection_rate?: number
    per_unknown_class?: Record<string, { n: number; rejection_rate: number }>
  }
  const dec = metrics.decision as {
    known_test?: { label_pct: number; abstain_pct: number; reject_pct: number }
    unknown_test?: { label_pct: number; abstain_pct: number; reject_pct: number }
    label_accuracy_on_known?: number
  }

  const perClassData = cls.per_class
    ? Object.entries(cls.per_class)
        .filter(([k]) => !k.startsWith('macro') && !k.startsWith('weighted') && k !== 'accuracy')
        .map(([name, v]) => ({
          name,
          precision: +(v.precision * 100).toFixed(1),
          recall: +(v.recall * 100).toFixed(1),
          f1: +(v['f1-score'] * 100).toFixed(1),
        }))
    : []

  const pct = (v?: number) => (v != null ? `${(v * 100).toFixed(1)}%` : '—')

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Model Evaluation</h1>

      {/* Model info */}
      <Card title="Model Information">
        <div className="grid grid-cols-2 gap-4 text-sm md:grid-cols-4">
          <div><div className="text-xs text-slate-500">Architecture</div><div className="mt-1">{info.model_type}</div></div>
          <div><div className="text-xs text-slate-500">Features</div><div className="mt-1">{info.n_features}</div></div>
          <div><div className="text-xs text-slate-500">Trained on</div><div className="mt-1">{info.trained_on}</div></div>
          <div>
            <div className="text-xs text-slate-500">Thresholds</div>
            <div className="mt-1">
              OOD ≥ {info.thresholds.ood_threshold?.toFixed(3)} · Conf ≥ {info.thresholds.confidence_threshold?.toFixed(3)}
            </div>
          </div>
        </div>
        <div className="mt-4">
          <div className="mb-2 text-xs text-slate-500">Known classes</div>
          <div className="flex flex-wrap gap-2">
            {Object.values(info.classes).map((c) => (
              <span key={c} className="rounded-full border border-cyan-500/30 bg-cyan-500/10 px-3 py-1 text-xs text-cyan-300">
                {c}
              </span>
            ))}
          </div>
        </div>
      </Card>

      {/* Classification metrics */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <StatCard label="Accuracy" value={pct(cls.accuracy)} accent="cyan" />
        <StatCard label="Precision (w)" value={pct(cls.precision_weighted)} accent="green" />
        <StatCard label="Recall (w)" value={pct(cls.recall_weighted)} accent="green" />
        <StatCard label="F1 (w)" value={pct(cls.f1_weighted)} accent="green" />
      </div>

      {/* Per-class chart */}
      <Card title="Per-Class Performance (%)">
        <ResponsiveContainer width="100%" height={280}>
          <BarChart data={perClassData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis dataKey="name" tick={{ fill: '#94a3b8', fontSize: 11 }} />
            <YAxis domain={[0, 100]} tick={{ fill: '#94a3b8', fontSize: 11 }} />
            <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #334155' }} />
            <Legend />
            <Bar dataKey="precision" fill="#22d3ee" radius={[4, 4, 0, 0]} />
            <Bar dataKey="recall" fill="#34d399" radius={[4, 4, 0, 0]} />
            <Bar dataKey="f1" fill="#a78bfa" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </Card>

      {/* OOD metrics */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <StatCard label="OOD AUROC" value={ood.auroc?.toFixed(4) ?? '—'} sub="known vs unknown separation" accent="cyan" />
        <StatCard label="OOD AUPRC" value={ood.auprc?.toFixed(4) ?? '—'} accent="cyan" />
        <StatCard label="Unknown Rejection" value={pct(ood.unknown_rejection_rate)} sub="at 95% known acceptance" accent="red" />
        <StatCard label="Label Accuracy" value={pct(dec.label_accuracy_on_known)} sub="among LABEL decisions" accent="green" />
      </div>

      {/* OOD per-class + decision breakdown */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card title="Unknown-Class Rejection Rates">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-slate-800 text-xs uppercase text-slate-500">
                <th className="py-2">Class</th><th className="py-2">n</th><th className="py-2">Rejection</th>
              </tr>
            </thead>
            <tbody>
              {ood.per_unknown_class &&
                Object.entries(ood.per_unknown_class).map(([name, v]) => (
                  <tr key={name} className="border-b border-slate-800/50">
                    <td className="py-2 font-medium">{name}</td>
                    <td className="py-2">{v.n.toLocaleString()}</td>
                    <td className="py-2">{pct(v.rejection_rate)}</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </Card>

        <Card title="Three-Way Decision Outcomes">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-slate-800 text-xs uppercase text-slate-500">
                <th className="py-2"></th><th className="py-2">LABEL</th><th className="py-2">ABSTAIN</th><th className="py-2">REJECT</th>
              </tr>
            </thead>
            <tbody>
              <tr className="border-b border-slate-800/50">
                <td className="py-2 font-medium">Known test</td>
                <td className="py-2 text-emerald-300">{pct(dec.known_test?.label_pct)}</td>
                <td className="py-2 text-amber-300">{pct(dec.known_test?.abstain_pct)}</td>
                <td className="py-2 text-rose-300">{pct(dec.known_test?.reject_pct)}</td>
              </tr>
              <tr>
                <td className="py-2 font-medium">Unknown test</td>
                <td className="py-2 text-emerald-300">{pct(dec.unknown_test?.label_pct)}</td>
                <td className="py-2 text-amber-300">{pct(dec.unknown_test?.abstain_pct)}</td>
                <td className="py-2 text-rose-300">{pct(dec.unknown_test?.reject_pct)}</td>
              </tr>
            </tbody>
          </table>
        </Card>
      </div>
    </div>
  )
}
