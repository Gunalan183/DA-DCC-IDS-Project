import { useCallback, useEffect, useState } from 'react'
import { ChevronLeft, ChevronRight } from 'lucide-react'
import { apiService } from '../services/api'
import type { HistoryResponse, PredictionRecord } from '../types'
import { Card, DecisionBadge, PageLoader } from '../components/ui'

const DECISIONS = ['', 'LABEL', 'ABSTAIN', 'REJECT']
const ATTACKS = [
  '', 'normal', 'backdoor', 'injection', 'password', 'ddos', 'ransomware', 'dos',
]

export default function History() {
  const [data, setData] = useState<HistoryResponse | null>(null)
  const [page, setPage] = useState(1)
  const [decision, setDecision] = useState('')
  const [attack, setAttack] = useState('')
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  const [loading, setLoading] = useState(false)

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const res = await apiService.history({
        page,
        page_size: 25,
        decision: decision || undefined,
        attack_name: attack || undefined,
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
      })
      setData(res)
    } finally {
      setLoading(false)
    }
  }, [page, decision, attack, dateFrom, dateTo])

  useEffect(() => {
    load()
  }, [load])

  const resetPage = (setter: (v: string) => void) => (v: string) => {
    setter(v)
    setPage(1)
  }

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Prediction History</h1>

      {/* Filters */}
      <Card>
        <div className="flex flex-wrap items-end gap-3">
          <div>
            <label className="mb-1 block text-xs text-slate-400">Decision</label>
            <select
              value={decision}
              onChange={(e) => resetPage(setDecision)(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm"
            >
              {DECISIONS.map((d) => (
                <option key={d} value={d}>{d || 'All'}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-400">Attack</label>
            <select
              value={attack}
              onChange={(e) => resetPage(setAttack)(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm"
            >
              {ATTACKS.map((a) => (
                <option key={a} value={a}>{a || 'All'}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-400">From</label>
            <input
              type="date"
              value={dateFrom}
              onChange={(e) => resetPage(setDateFrom)(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-400">To</label>
            <input
              type="date"
              value={dateTo}
              onChange={(e) => resetPage(setDateTo)(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm"
            />
          </div>
          <div className="ml-auto text-sm text-slate-400">
            {data ? `${data.total.toLocaleString()} records` : ''}
          </div>
        </div>
      </Card>

      {/* Table */}
      <Card>
        {loading && !data ? (
          <PageLoader label="Loading prediction history…" />
        ) : (
        <>
        <div className="max-h-[32rem] overflow-auto">
          <table className="w-full text-left text-sm">
            <thead className="sticky top-0 bg-slate-900">
              <tr className="border-b border-slate-800 text-xs uppercase text-slate-500">
                <th className="px-3 py-2">ID</th>
                <th className="px-3 py-2">Time</th>
                <th className="px-3 py-2">Src IP</th>
                <th className="px-3 py-2">Proto</th>
                <th className="px-3 py-2">Predicted</th>
                <th className="px-3 py-2">Conf</th>
                <th className="px-3 py-2">OOD</th>
                <th className="px-3 py-2">Decision</th>
              </tr>
            </thead>
            <tbody>
              {(data?.items ?? []).map((r: PredictionRecord) => (
                <tr key={r.id} className="border-b border-slate-800/50 hover:bg-slate-800/30">
                  <td className="px-3 py-2 text-slate-500">{r.id}</td>
                  <td className="px-3 py-2 text-xs text-slate-400">
                    {new Date(r.timestamp).toLocaleString()}
                  </td>
                  <td className="px-3 py-2 font-mono text-xs">{r.src_ip ?? '—'}</td>
                  <td className="px-3 py-2 uppercase">{r.proto ?? '—'}</td>
                  <td className="px-3 py-2">{r.attack_name ?? '—'}</td>
                  <td className="px-3 py-2">{r.confidence != null ? `${(r.confidence * 100).toFixed(1)}%` : '—'}</td>
                  <td className="px-3 py-2">{r.ood_score != null ? r.ood_score.toFixed(3) : '—'}</td>
                  <td className="px-3 py-2">{r.decision ? <DecisionBadge decision={r.decision} /> : '—'}</td>
                </tr>
              ))}
              {data && data.items.length === 0 && (
                <tr>
                  <td colSpan={8} className="px-3 py-8 text-center text-slate-500">
                    No predictions match the current filters.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        {data && data.pages > 1 && (
          <div className="mt-4 flex items-center justify-between text-sm">
            <button
              disabled={page <= 1 || loading}
              onClick={() => setPage((p) => p - 1)}
              className="flex items-center gap-1 rounded-lg border border-slate-700 px-3 py-1.5 disabled:opacity-40"
            >
              <ChevronLeft className="h-4 w-4" /> Prev
            </button>
            <span className="text-slate-400">
              Page {data.page} / {data.pages}
            </span>
            <button
              disabled={page >= data.pages || loading}
              onClick={() => setPage((p) => p + 1)}
              className="flex items-center gap-1 rounded-lg border border-slate-700 px-3 py-1.5 disabled:opacity-40"
            >
              Next <ChevronRight className="h-4 w-4" />
            </button>
          </div>
        )}
        </>
        )}
        {loading && data && (
          <div className="mt-3 flex items-center gap-2 text-xs text-slate-500">
            <span className="h-3 w-3 animate-spin rounded-full border border-slate-600 border-t-violet-400" />
            Refreshing…
          </div>
        )}
      </Card>
    </div>
  )
}
