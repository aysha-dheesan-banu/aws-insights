import { useState, useMemo } from 'react'
import { useExplorer } from '../hooks/useApi'
import Spinner, { ErrorBox, EmptyState } from '../components/States'
import { fmt } from '../utils/format'
import { fmtHeader } from '../utils/domain'

const PAGE_SIZE = 20

// Static columns removed for dynamic generation

export default function ExplorerPage() {
  const { data, loading, error } = useExplorer()

  const [search,  setSearch]  = useState('')
  const [page,    setPage]    = useState(1)
  const [sortCol, setSortCol] = useState('revenue')
  const [sortDir, setSortDir] = useState('desc')

  // all rows come from the dedicated /api/explorer endpoint
  const rows = data?.rows ?? []

  const COLS = useMemo(() => {
    if (rows.length === 0) return []
    // Define preferred order for main columns
    const preferred = ['sale_id', 'sale_date', 'product', 'category', 'region', 'units_sold', 'unit_price', 'revenue']
    const allKeys = Object.keys(rows[0])
    
    // Sort keys based on preferred order, then alphabetically for the rest
    const sortedKeys = [...allKeys].sort((a, b) => {
      const idxA = preferred.indexOf(a), idxB = preferred.indexOf(b)
      if (idxA !== -1 && idxB !== -1) return idxA - idxB
      if (idxA !== -1) return -1
      if (idxB !== -1) return 1
      return a.localeCompare(b)
    })

    return sortedKeys.map(k => ({ key: k, label: fmtHeader(k) }))
  }, [rows])

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase()
    if (!q) return rows
    return rows.filter(r =>
      String(r.product  ?? '').toLowerCase().includes(q) ||
      String(r.region   ?? '').toLowerCase().includes(q) ||
      String(r.sale_id  ?? '').toLowerCase().includes(q) ||
      String(r.category ?? '').toLowerCase().includes(q)
    )
  }, [rows, search])

  const sorted = useMemo(() => {
    return [...filtered].sort((a, b) => {
      const av = a[sortCol] ?? ''
      const bv = b[sortCol] ?? ''
      // numeric sort
      const an = parseFloat(av), bn = parseFloat(bv)
      if (!isNaN(an) && !isNaN(bn)) return sortDir === 'asc' ? an - bn : bn - an
      // string sort
      return sortDir === 'asc'
        ? String(av).localeCompare(String(bv))
        : String(bv).localeCompare(String(av))
    })
  }, [filtered, sortCol, sortDir])

  const totalPages = Math.max(1, Math.ceil(sorted.length / PAGE_SIZE))
  const safePage   = Math.min(page, totalPages)
  const pageRows   = sorted.slice((safePage - 1) * PAGE_SIZE, safePage * PAGE_SIZE)

  const toggleSort = (col) => {
    if (sortCol === col) {
      setSortDir(d => d === 'asc' ? 'desc' : 'asc')
    } else {
      setSortCol(col)
      setSortDir('desc')
      setPage(1)
    }
  }

  const handleSearch = (e) => {
    setSearch(e.target.value)
    setPage(1)
  }

  if (loading) return <Spinner />
  if (error)   return <ErrorBox message={error} />

  return (
    <div className="space-y-4">

      {/* Search + stats bar */}
      <div className="flex items-center gap-4 flex-wrap">
        <input
          type="text"
          placeholder="Search by product, region, sale ID, category…"
          value={search}
          onChange={handleSearch}
          className="flex-1 min-w-[240px] bg-surface-card border border-surface-border
                     rounded-lg px-4 py-2 text-sm text-white placeholder-surface-muted
                     focus:outline-none focus:border-brand-500 transition-colors"
        />
        <div className="flex gap-4 text-xs text-surface-muted shrink-0">
          <span>
            Showing <span className="text-white font-medium">{filtered.length.toLocaleString()}</span>
            {' '}of <span className="text-white font-medium">{rows.length.toLocaleString()}</span> rows
          </span>
          {search && (
            <button
              onClick={() => { setSearch(''); setPage(1) }}
              className="text-brand-400 hover:text-brand-300 transition-colors"
            >
              Clear ✕
            </button>
          )}
        </div>
      </div>

      {/* Table */}
      <div className="card overflow-x-auto p-0">
        {rows.length === 0 ? (
          <EmptyState message="No data found. Run the pipeline first: python run_pipeline_pandas.py" />
        ) : pageRows.length === 0 ? (
          <EmptyState message="No rows match your search." />
        ) : (
          <table className="table-base">
            <thead>
              <tr>
                {COLS.map(c => (
                  <th
                    key={c.key}
                    onClick={() => toggleSort(c.key)}
                    className="cursor-pointer select-none whitespace-nowrap hover:text-white transition-colors"
                  >
                    {c.label}
                    <span className="ml-1 text-[10px]">
                      {sortCol === c.key
                        ? (sortDir === 'asc' ? '↑' : '↓')
                        : <span className="opacity-25">↕</span>
                      }
                    </span>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {pageRows.map((r, i) => (
                <tr key={`${r.sale_id || i}-${i}`}>
                  {COLS.map(c => {
                    const val = r[c.key]
                    let className = ""
                    let content = val

                    if (c.key === 'sale_id') {
                      className = "font-mono text-xs text-brand-400"
                    } else if (c.key === 'revenue' || c.key === 'unit_price') {
                      className = "text-right tabular-nums font-semibold text-emerald-400"
                      content = fmt.currency(val)
                    } else if (c.key === 'units_sold') {
                      className = "text-right tabular-nums"
                      content = fmt.number(val)
                    } else if (typeof val === 'number') {
                      className = "text-right tabular-nums"
                    } else if (c.key === 'product' || c.key.includes('title')) {
                      className = "font-medium"
                    } else {
                      className = "text-surface-muted whitespace-nowrap"
                    }

                    return <td key={c.key} className={className}>{content}</td>
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between text-sm">
          <span className="text-surface-muted">
            Page <span className="text-white">{safePage}</span> of {totalPages}
          </span>
          <div className="flex items-center gap-1">
            <button
              className="btn-ghost text-xs px-3 py-1.5 disabled:opacity-30"
              disabled={safePage === 1}
              onClick={() => setPage(1)}
            >
              «
            </button>
            <button
              className="btn-ghost text-xs px-3 py-1.5 disabled:opacity-30"
              disabled={safePage === 1}
              onClick={() => setPage(p => p - 1)}
            >
              ← Prev
            </button>
            <span className="px-3 py-1.5 text-xs text-surface-muted">
              {(safePage - 1) * PAGE_SIZE + 1}–{Math.min(safePage * PAGE_SIZE, sorted.length)}
            </span>
            <button
              className="btn-ghost text-xs px-3 py-1.5 disabled:opacity-30"
              disabled={safePage === totalPages}
              onClick={() => setPage(p => p + 1)}
            >
              Next →
            </button>
            <button
              className="btn-ghost text-xs px-3 py-1.5 disabled:opacity-30"
              disabled={safePage === totalPages}
              onClick={() => setPage(totalPages)}
            >
              »
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
