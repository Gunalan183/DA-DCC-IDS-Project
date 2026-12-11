import { useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { FileUp, Loader2, UploadCloud } from 'lucide-react'
import { apiService } from '../services/api'
import type { BatchPredictResponse } from '../types'
import { Card, StatCard } from '../components/ui'

export default function Upload() {
  const fileRef = useRef<HTMLInputElement>(null)
  const navigate = useNavigate()
  const [file, setFile] = useState<File | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [result, setResult] = useState<BatchPredictResponse | null>(null)

  const handleRun = async () => {
    if (!file) return
    setLoading(true)
    setError(null)
    try {
      // Register dataset, then run batch prediction
      await apiService.uploadDataset(file)
      const res = await apiService.predictBatch(file)
      setResult(res)
      // Hand results to the Results page via router state
      navigate('/results', { state: { batch: res } })
    } catch (e: unknown) {
      const msg =
        (e as { response?: { data?: { detail?: string } } })?.response?.data
          ?.detail ?? String(e)
      setError(msg)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <h1 className="text-2xl font-bold">Upload Dataset</h1>

      <Card>
        <div className="space-y-4">
          <p className="text-sm text-slate-400">
            Upload a TON_IoT-format CSV file (columns like{' '}
            <code className="text-cyan-300">src_ip, src_port, proto, duration, ...</code>).
            The file is registered, preprocessed, and every row is scored by the
            three-way decision engine.
          </p>

          <button
            onClick={() => fileRef.current?.click()}
            className="flex w-full flex-col items-center justify-center gap-2 rounded-xl border-2 border-dashed border-slate-700 bg-slate-900/40 px-6 py-12 text-slate-400 transition-colors hover:border-cyan-500/50 hover:text-cyan-300"
          >
            <UploadCloud className="h-10 w-10" />
            {file ? (
              <span className="font-medium text-slate-200">{file.name}</span>
            ) : (
              <span>Click to select a .csv file</span>
            )}
            {file && (
              <span className="text-xs text-slate-500">
                {(file.size / 1024 / 1024).toFixed(2)} MB
              </span>
            )}
          </button>
          <input
            ref={fileRef}
            type="file"
            accept=".csv"
            className="hidden"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          />

          {error && (
            <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
              {error}
            </div>
          )}

          <button
            onClick={handleRun}
            disabled={!file || loading}
            className="flex w-full items-center justify-center gap-2 rounded-lg bg-cyan-500 px-4 py-3 font-semibold text-slate-950 transition-colors hover:bg-cyan-400 disabled:cursor-not-allowed disabled:opacity-40"
          >
            {loading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" /> Processing…
              </>
            ) : (
              <>
                <FileUp className="h-4 w-4" /> Upload &amp; Run Predictions
              </>
            )}
          </button>
        </div>
      </Card>

      {result && (
        <div className="grid grid-cols-3 gap-4">
          <StatCard label="Rows" value={result.n_rows.toLocaleString()} />
          <StatCard label="LABEL" value={result.decision_counts.LABEL ?? 0} accent="green" />
          <StatCard label="REJECT" value={result.decision_counts.REJECT ?? 0} accent="red" />
        </div>
      )}
    </div>
  )
}
