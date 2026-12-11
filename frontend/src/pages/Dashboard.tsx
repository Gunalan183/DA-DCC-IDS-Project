import { useEffect, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { apiService } from '../services/api'
import type {
  DashboardSummary,
  DistributionItem,
  TimelineItem,
} from '../types'
import { Card, StatCard } from '../components/ui'

const PIE_COLORS = [
  '#22d3ee', '#34d399', '#fbbf24', '#fb7185', '#a78bfa',
  '#f97316', '#38bdf8', '#e879f9', '#4ade80', '#facc15',
]

const DECISION_COLORS: Record<string, string> = {
  LABEL: '#34d399',
  ABSTAIN: '#fbbf24',
  REJECT: '#fb7185',
}

export default function Dashboard() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null)
  const [attacks, setAttacks] = useState<DistributionItem[]>([])
  const [decisions, setDecisions] = useState<DistributionItem[]>([])
  const [timeline, setTimeline] = useState<TimelineItem[]>([])
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    Promise.all([
      apiService.dashboardSummary(),
      apiService.attackDistribution(),
      apiService.decisionDistribution(),
      apiService.timeline(30),
    ])
      .then(([s, a, d, t]) => {
        setSummary(s)
        setAttacks(a)
        setDecisions(d)
        setTimeline(t)
      })
      .catch((e) => setError(String(e)))
  }, [])

  if (error)
    return <div className="text-rose-400">Failed to load dashboard: {error}</div>
  if (!summary)
    return <div className="text-slate-400">Loading dashboard…</div>

  const dc = summary.decision_counts
  const totalDecisions = Object.values(dc).reduce((a, b) => a + b, 0) || 1

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Dashboard Overview</h1>

      {/* Stat cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Total Predictions" value={summary.total_predictions.toLocaleString()} sub={`${summary.total_datasets} dataset(s) uploaded`} />
        <StatCard label="LABEL" value={dc.LABEL ?? 0} sub={`${(((dc.LABEL ?? 0) / totalDecisions) * 100).toFixed(1)}% confident known`} accent="green" />
        <StatCard label="ABSTAIN" value={dc.ABSTAIN ?? 0} sub={`${(((dc.ABSTAIN ?? 0) / totalDecisions) * 100).toFixed(1)}% uncertain`} accent="amber" />
        <StatCard label="REJECT" value={dc.REJECT ?? 0} sub={`${(((dc.REJECT ?? 0) / totalDecisions) * 100).toFixed(1)}% likely unknown`} accent="red" />
      </div>

      {/* Charts row 1 */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card title="Decision Distribution">
          <ResponsiveContainer width="100%" height={260}>
            <PieChart>
              <Pie
                data={decisions.map((d) => ({ name: d.name, value: d.count }))}
                dataKey="value"
                nameKey="name"
                innerRadius={55}
                outerRadius={90}
                paddingAngle={3}
              >
                {decisions.map((d) => (
                  <Cell key={d.name} fill={DECISION_COLORS[d.name] ?? '#64748b'} />
                ))}
              </Pie>
              <Tooltip />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </Card>

        <Card title="Attack Type Distribution">
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={attacks} layout="vertical" margin={{ left: 20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis type="number" tick={{ fill: '#94a3b8', fontSize: 11 }} />
              <YAxis
                type="category"
                dataKey="name"
                width={90}
                tick={{ fill: '#94a3b8', fontSize: 11 }}
              />
              <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #334155' }} />
              <Bar dataKey="count" fill="#22d3ee" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </Card>
      </div>

      {/* Timeline */}
      <Card title="Predictions Over Time (last 30 days)">
        <ResponsiveContainer width="100%" height={240}>
          <BarChart data={timeline}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis dataKey="date" tick={{ fill: '#94a3b8', fontSize: 11 }} />
            <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} allowDecimals={false} />
            <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #334155' }} />
            <Bar dataKey="count" fill="#a78bfa" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </Card>

      {/* Color legend note */}
      <div className="flex flex-wrap gap-4 text-xs text-slate-400">
        <span className="flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full bg-emerald-400" /> LABEL — confident known class
        </span>
        <span className="flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full bg-amber-400" /> ABSTAIN — uncertain
        </span>
        <span className="flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full bg-rose-400" /> REJECT — likely unknown attack
        </span>
      </div>
    </div>
  )
}
