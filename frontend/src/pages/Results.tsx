import { useMemo } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { Download } from 'lucide-react'
import type { BatchPredictResponse } from '../types'
import { Card, DecisionBadge, StatCard } from '../components/ui'

export default function Results() {
  const location = useLocation()
  const navigate = useNavigate()
  const batch = (location.state as { batch?: BatchPredictResponse } | null)?.batch

  const rows = useMemo(() => batch?.results ?? [], [batch])

  const downloadCsv = () => {
    if (!rows.length) return
    const header = [
      'attack_class', 'attack_name', 'confidence', 'ood_score', 'decision', 'reason',
    ]
    const csv = [
      header.join(','),
      ...rows.map((r) =>
        [r.attack_class, r.attack_name, r.confidence.toFixed(4), r.ood_score.toFixed(4), r.decision, `"${r.reason.replace(/"/g, '""')}"`].join(','),
      ),
    ].join('\n')
    const blob = new Blob([csv], { type: 'text/csv' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `predictions_${batch?.filename ?? 'results'}.csv`
    a.click()
    URL.revokeObjectURL(url)
  }

  if (!batch) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-bold">Prediction Results</h1>
        <Card>
          <p className="text-slate-400">
            No batch results in this session.{' '}
            <button className="text-violet-400 underline" onClick={() => navigate('/upload')}>
              Upload a dataset
            </button>{' '}
            to run predictions, or browse the{' '}
            <button className="text-violet-400 underline" onClick={() => navigate('/history')}>
              prediction history
            </button>
            .
          </p>
        </Card>
      </div>
    )
  }

  const dc = batch.decision_counts
  const total = Object.values(dc).reduce((a, b) => a + b, 0) || 1

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Prediction Results</h1>
          <p className="mt-1 text-sm text-slate-400">
            {batch.filename} — {batch.n_rows.toLocaleString()} rows
            {batch.truncated && ` (showing first ${rows.length.toLocaleString()})`}
          </p>
        </div>
        <button
          onClick={downloadCsv}
          className="flex items-center gap-2 rounded-lg border border-slate-700 px-4 py-2 text-sm text-slate-300 hover:border-violet-500/50 hover:text-violet-300"
        >
          <Download className="h-4 w-4" /> Download CSV
        </button>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatCard label="LABEL" value={dc.LABEL ?? 0} sub={`${(((dc.LABEL ?? 0) / total) * 100).toFixed(1)}%`} accent="green" />
        <StatCard label="ABSTAIN" value={dc.ABSTAIN ?? 0} sub={`${(((dc.ABSTAIN ?? 0) / total) * 100).toFixed(1)}%`} accent="amber" />
        <StatCard label="REJECT" value={dc.REJECT ?? 0} sub={`${(((dc.REJECT ?? 0) / total) * 100).toFixed(1)}%`} accent="red" />
      </div>

      <Card>
        <div className="max-h-[32rem] overflow-auto">
          <table className="w-full text-left text-sm">
            <thead className="sticky top-0 bg-slate-900">
              <tr className="border-b border-slate-800 text-xs uppercase text-slate-500">
                <th className="px-3 py-2">#</th>
                <th className="px-3 py-2">Predicted</th>
                <th className="px-3 py-2">Confidence</th>
                <th className="px-3 py-2">OOD Score</th>
                <th className="px-3 py-2">Decision</th>
                <th className="px-3 py-2">Reason</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r, i) => (
                <tr key={i} className="border-b border-slate-800/50 hover:bg-slate-800/30">
                  <td className="px-3 py-2 text-slate-500">{i + 1}</td>
                  <td className="px-3 py-2 font-medium">{r.attack_name}</td>
                  <td className="px-3 py-2">{(r.confidence * 100).toFixed(1)}%</td>
                  <td className="px-3 py-2">{r.ood_score.toFixed(3)}</td>
                  <td className="px-3 py-2"><DecisionBadge decision={r.decision} /></td>
                  <td className="max-w-md truncate px-3 py-2 text-xs text-slate-400" title={r.reason}>
                    {r.reason}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  )
}
