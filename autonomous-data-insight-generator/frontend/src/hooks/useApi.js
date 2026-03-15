import { useState, useEffect, useCallback, useContext } from 'react'
import axios from 'axios'
import { useAuth } from './useAuth'

function useApi(url) {
  const auth = useAuth()
  const dataVersion = auth?.dataVersion ?? 0
  const [data,    setData]    = useState(null)
  const [loading, setLoading] = useState(true)
  const [error,   setError]   = useState(null)

  const fetch = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await axios.get(url)
      setData(res.data)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }, [url, dataVersion]) // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => { fetch() }, [fetch])

  return { data, loading, error, refetch: fetch }
}

export const useLatestReport  = () => useApi('/api/report/latest')
export const useInsights      = () => useApi('/api/insights')
export const useAnomalies     = () => useApi('/api/anomalies')
export const useSummary       = () => useApi('/api/summary')
export const useReportList    = () => useApi('/api/reports')
export const useTimeSeries    = () => useApi('/api/timeseries')
export const useProductStats  = () => useApi('/api/products')
export const useRegionStats   = () => useApi('/api/regions')
export const useExplorer      = () => useApi('/api/explorer')
export const usePublicStats   = () => useApi('/api/stats')
