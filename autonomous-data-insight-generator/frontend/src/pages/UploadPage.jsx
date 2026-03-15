import { useState, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import axios from 'axios'
import clsx from 'clsx'
import { useAuth } from '../hooks/useAuth'

export default function UploadPage() {
  const { bumpData } = useAuth()
  const navigate = useNavigate()
  const [stage,    setStage]    = useState('idle')
  const [file,     setFile]     = useState(null)
  const [progress, setProgress] = useState(0)
  const [result,   setResult]   = useState(null)
  const [errMsg,   setErrMsg]   = useState('')
  const [dragging, setDragging] = useState(false)
  const inputRef = useRef()

  const handleFile = (f) => {
    if (!f) return
    if (!f.name.endsWith('.csv')) { setErrMsg('Only CSV files are supported.'); return }
    setFile(f)
    setErrMsg('')
    setStage('idle')
  }

  const handleDrop = (e) => {
    e.preventDefault()
    setDragging(false)
    handleFile(e.dataTransfer.files[0])
  }

  const handleSubmit = async () => {
    if (!file) return
    setStage('uploading')
    setProgress(0)
    const form = new FormData()
    form.append('file', file)
    try {
      const res = await axios.post('/api/upload', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
        onUploadProgress: (e) => setProgress(Math.round(e.loaded / e.total * 50)),
      })
      setStage('processing')
      setProgress(60)
      // poll for completion
      const poll = setInterval(async () => {
        try {
          const status = await axios.get(`/api/job/${res.data.job_id}`)
          setProgress(status.data.progress ?? 80)
          if (status.data.status === 'done') {
            clearInterval(poll)
            setResult(status.data)
            setStage('done')
            setProgress(100)
            bumpData()  // refresh all pages with new data
          } else if (status.data.status === 'error') {
            clearInterval(poll)
            setErrMsg(status.data.message ?? 'Pipeline failed.')
            setStage('error')
          }
        } catch { clearInterval(poll); setStage('error'); setErrMsg('Lost connection to server.') }
      }, 2000)
    } catch (e) {
      setErrMsg(e.response?.data?.error ?? e.message)
      setStage('error')
    }
  }

  const reset = () => { setStage('idle'); setFile(null); setProgress(0); setResult(null); setErrMsg('') }

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <p className="text-sm text-surface-muted">
        Upload a CSV sales dataset. The pipeline will automatically clean, analyse,
        and generate insights — no configuration needed.
      </p>

      {/* Drop zone */}
      <div
        onDragOver={e => { e.preventDefault(); setDragging(true) }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        onClick={() => inputRef.current?.click()}
        className={clsx(
          'border-2 border-dashed rounded-xl p-12 text-center cursor-pointer transition-colors',
          dragging
            ? 'border-brand-400 bg-brand-600/10'
            : file
              ? 'border-emerald-500/50 bg-emerald-500/5'
              : 'border-surface-border hover:border-brand-500/50 hover:bg-surface-card'
        )}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".csv"
          className="hidden"
          onChange={e => handleFile(e.target.files[0])}
        />
        {file ? (
          <div className="space-y-2">
            <div className="text-3xl">📄</div>
            <p className="font-medium text-emerald-400">{file.name}</p>
            <p className="text-xs text-surface-muted">{(file.size / 1024).toFixed(1)} KB</p>
          </div>
        ) : (
          <div className="space-y-2">
            <div className="text-3xl">⬆</div>
            <p className="font-medium">Drop a CSV file here</p>
            <p className="text-xs text-surface-muted">or click to browse</p>
          </div>
        )}
      </div>

      {/* Error */}
      {errMsg && (
        <div className="card border-red-500/30 bg-red-500/10 text-red-400 text-sm">
          ⚠ {errMsg}
        </div>
      )}

      {/* Progress */}
      {(stage === 'uploading' || stage === 'processing') && (
        <div className="card space-y-3">
          <div className="flex justify-between text-sm">
            <span>{stage === 'uploading' ? 'Uploading…' : 'Running pipeline…'}</span>
            <span className="text-brand-400">{progress}%</span>
          </div>
          <div className="h-2 bg-surface-border rounded-full overflow-hidden">
            <div
              className="h-full bg-brand-500 rounded-full transition-all duration-300"
              style={{ width: `${progress}%` }}
            />
          </div>
          <div className="flex gap-2 text-xs text-surface-muted">
            {['Upload', 'Clean', 'Analyse', 'Report'].map((s, i) => (
              <span
                key={s}
                className={clsx(
                  'flex items-center gap-1',
                  progress >= (i + 1) * 25 ? 'text-emerald-400' : ''
                )}
              >
                {progress >= (i + 1) * 25 ? '✓' : '○'} {s}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Success */}
      {stage === 'done' && result && (
        <div className="card border-emerald-500/30 bg-emerald-500/5 space-y-3">
          <p className="text-emerald-400 font-semibold">✓ Pipeline completed successfully</p>
          <div className="grid grid-cols-3 gap-3 text-center text-sm">
            <div>
              <div className="text-lg font-bold text-brand-400">{result.records?.toLocaleString()}</div>
              <div className="text-xs text-surface-muted">Records</div>
            </div>
            <div>
              <div className="text-lg font-bold text-emerald-400">${result.revenue?.toLocaleString(undefined, { maximumFractionDigits: 0 })}</div>
              <div className="text-xs text-surface-muted">Revenue</div>
            </div>
            <div>
              <div className="text-lg font-bold text-red-400">{result.anomalies}</div>
              <div className="text-xs text-surface-muted">Anomalies</div>
            </div>
          </div>
          <div className="flex gap-2">
            <button onClick={() => navigate('/dashboard')} className="btn-primary text-xs">View Dashboard</button>
            <button onClick={reset} className="btn-ghost text-xs border border-surface-border">Upload Another</button>
          </div>
        </div>
      )}

      {/* Actions */}
      {(stage === 'idle' || stage === 'error') && (
        <div className="flex gap-3">
          <button
            onClick={handleSubmit}
            disabled={!file}
            className="btn-primary"
          >
            Run Pipeline
          </button>
          {file && (
            <button onClick={reset} className="btn-ghost border border-surface-border">
              Clear
            </button>
          )}
        </div>
      )}

      {/* Format guide */}
      <div className="card text-xs text-surface-muted space-y-2">
        <p className="font-semibold text-white">Expected CSV columns</p>
        <p className="font-mono bg-surface-border/30 rounded p-2 leading-relaxed">
          sale_id, sale_date, product, category, region,<br />
          units_sold, unit_price, revenue, sales_rep, customer_segment
        </p>
        <p>Dates should be in <span className="font-mono">YYYY-MM-DD</span> format.
           Missing values and duplicates are handled automatically.</p>
      </div>
    </div>
  )
}
