import { useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  CheckCircle2,
  FileSpreadsheet,
  FileUp,
  Loader2,
  ScanSearch,
  UploadCloud,
  X,
} from 'lucide-react'
import { apiService } from '../services/api'
import type { BatchPredictResponse } from '../types'
import { Card } from '../components/ui'

const STAGES = [
  { icon: UploadCloud, label: 'Uploading & registering dataset' },
  { icon: ScanSearch, label: 'Preprocessing & feature engineering' },
  { icon: FileUp, label: 'Scoring every row (3-way decision)' },
]

export default function Upload() {
  const fileRef = useRef<HTMLInputElement>(null)
  const navigate = useNavigate()
  const [file, setFile] = useState<File | null>(null)
  const [dragging, setDragging] = useState(false)
  const [loading, setLoading] = useState(false)
  const [stage, setStage] = useState(0)
  const [error, setError] = useState<string | null>(null)
  const [result, setResult] = useState<BatchPredictResponse | null>(null)

  const pick = (f?: File | null) => {
    if (f && f.name.toLowerCase().endsWith('.csv')) setFile(f)
    else if (f) setError('Only .csv files are supported')
  }

  const handleRun = async () => {
    if (!file) return
    setLoading(true)
    setError(null)
    setResult(null)
    try {
      setStage(0)
      await apiService.uploadDataset(file)
      setStage(1)
      const res = await apiService.predictBatch(file)
      setResult(res)
      setStage(2)
      navigate('/results', { state: { batch: res } })
    } catch (e: unknown) {
      const msg =
        (e as { response?: { data?: { detail?: string } } })?.response?.data
          ?.detail ?? String(e)
      setError(msg)
    } finally {
      setLoading(false)
      setStage(0)
    }
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      {/* Header */}
      <div>
        <div className="flex items-center gap-2 text-[11px] font-medium uppercase tracking-widest text-violet-400/80">
          <FileUp className="h-3.5 w-3.5" /> Batch inference
        </div>
        <h1 className="mt-1 text-2xl font-bold tracking-tight">Upload Dataset</h1>
        <p className="mt-1 text-sm text-slate-500">
          Score a TON_IoT-format CSV through the full paper pipeline — preprocessing,
          closed-set stack, 7-signal OOD fusion, and the three-way decision rule.
        </p>
      </div>

      {/* Drop zone */}
      <Card>
        <div
          onDragOver={(e) => {
            e.preventDefault()
            setDragging(true)
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault()
            setDragging(false)
            pick(e.dataTransfer.files?.[0])
          }}
          onClick={() => !loading && fileRef.current?.click()}
          className={`flex cursor-pointer flex-col items-center justify-center gap-3 rounded-2xl border-2 border-dashed px-6 py-14 transition-all ${
            dragging
              ? 'border-violet-400 bg-violet-500/10'
              : file
                ? 'border-violet-500/40 bg-violet-500/5'
                : 'border-slate-700 bg-slate-950/30 backdrop-blur-md hover:border-violet-500/40 hover:bg-violet-500/5'
          }`}
        >
          {file ? (
            <>
              <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-violet-500/15 text-violet-300">
                <FileSpreadsheet className="h-7 w-7" />
              </div>
              <div className="text-center">
                <div className="font-semibold text-slate-100">{file.name}</div>
                <div className="mt-1 text-xs text-slate-500">
                  {(file.size / 1024 / 1024).toFixed(2)} MB · click or drop to replace
                </div>
              </div>
              <button
                onClick={(e) => {
                  e.stopPropagation()
                  setFile(null)
                }}
                className="mt-1 flex items-center gap-1 rounded-full border border-slate-700 px-3 py-1 text-xs text-slate-400 hover:border-rose-500/40 hover:text-rose-300"
              >
                <X className="h-3 w-3" /> Remove
              </button>
            </>
          ) : (
            <>
              <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-slate-800/80 text-slate-400">
                <UploadCloud className="h-7 w-7" />
              </div>
              <div className="text-center">
                <div className="font-medium text-slate-200">Drop your CSV here</div>
                <div className="mt-1 text-xs text-slate-500">
                  or click to browse · expects TON_IoT schema (src_ip, proto, duration, …)
                </div>
              </div>
            </>
          )}
        </div>
        <input
          ref={fileRef}
          type="file"
          accept=".csv"
          className="hidden"
          onChange={(e) => pick(e.target.files?.[0])}
        />
      </Card>

      {/* Pipeline steps */}
      <Card title="Pipeline">
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          {STAGES.map((s, i) => {
            const Icon = s.icon
            const done = loading && stage > i
            const active = loading && stage === i
            return (
              <div
                key={s.label}
                className={`flex items-center gap-3 rounded-xl border p-3 transition-colors ${
                  done
                    ? 'border-emerald-500/30 bg-emerald-500/5'
                    : active
                      ? 'border-violet-500/40 bg-violet-500/5'
                      : 'border-slate-800 bg-slate-950/30 backdrop-blur-md'
                }`}
              >
                <div
                  className={`flex h-8 w-8 items-center justify-center rounded-lg ${
                    done
                      ? 'bg-emerald-500/15 text-emerald-300'
                      : active
                        ? 'bg-violet-500/15 text-violet-300'
                        : 'bg-slate-800 text-slate-500'
                  }`}
                >
                  {done ? (
                    <CheckCircle2 className="h-4 w-4" />
                  ) : active ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <Icon className="h-4 w-4" />
                  )}
                </div>
                <div className="text-xs">
                  <div className="font-medium text-slate-300">{s.label}</div>
                  <div className="text-[10px] uppercase tracking-wider text-slate-600">
                    step {i + 1}
                  </div>
                </div>
              </div>
            )
          })}
        </div>
      </Card>

      {error && (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
          {error}
        </div>
      )}

      {/* Run button */}
      <button
        onClick={handleRun}
        disabled={!file || loading}
        className="group flex w-full items-center justify-center gap-2 rounded-xl bg-violet-500 px-4 py-3.5 font-semibold text-slate-950 shadow-lg shadow-violet-500/20 transition-all hover:bg-violet-400 disabled:cursor-not-allowed disabled:opacity-40 disabled:shadow-none"
      >
        {loading ? (
          <>
            <Loader2 className="h-4 w-4 animate-spin" />
            {STAGES[Math.min(stage, STAGES.length - 1)].label}…
          </>
        ) : (
          <>
            <FileUp className="h-4 w-4 transition-transform group-hover:-translate-y-0.5" />
            Upload &amp; Run Predictions
          </>
        )}
      </button>

      {/* Inline result (shown briefly before navigation / if nav blocked) */}
      {result && (
        <Card title="Batch summary">
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
            {[
              ['Rows scored', result.n_rows.toLocaleString()],
              ['LABEL', String(result.decision_counts.LABEL ?? 0)],
              ['ABSTAIN', String(result.decision_counts.ABSTAIN ?? 0)],
              ['REJECT', String(result.decision_counts.REJECT ?? 0)],
            ].map(([k, v]) => (
              <div key={k} className="rounded-xl border border-slate-800 bg-slate-950/30 p-4 backdrop-blur-md">
                <div className="text-[10px] uppercase tracking-widest text-slate-500">{k}</div>
                <div className="mt-1 text-xl font-bold tabular-nums">{v}</div>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  )
}
