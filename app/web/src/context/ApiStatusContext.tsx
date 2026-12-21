import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from 'react'
import { pingApiHealth } from '@/lib/api'

export type ApiState = 'checking' | 'online' | 'degraded' | 'idle' | 'waking'

interface ApiStatusContextValue {
  state: ApiState
  elapsedSec: number
  latencyMs: number | null
  error: string | null
  checkNow: () => Promise<void>
  wakeApi: () => Promise<void>
}

const ApiStatusContext = createContext<ApiStatusContextValue | null>(null)

export function ApiStatusProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<ApiState>('checking')
  const [elapsedSec, setElapsedSec] = useState(0)
  const [latencyMs, setLatencyMs] = useState<number | null>(null)
  const [error, setError] = useState<string | null>(null)
  const wakingRef = useRef(false)

  const checkNow = useCallback(async () => {
    if (wakingRef.current) return
    setState('checking')
    setError(null)
    const res = await pingApiHealth(7000)
    if (res.ok && res.data?.status === 'ok') {
      setState('online')
      setLatencyMs(res.latencyMs)
    } else if (res.data?.status === 'degraded') {
      setState('degraded')
      setLatencyMs(res.latencyMs)
      setError('API reachable (artifact check degraded).')
    } else {
      setState('idle')
      setLatencyMs(null)
      setError(res.error ?? 'Render API is idle or sleeping.')
    }
  }, [])

  const wakeApi = useCallback(async () => {
    if (wakingRef.current) return
    wakingRef.current = true
    setState('waking')
    setElapsedSec(0)
    setError(null)

    const start = performance.now()
    const maxWaitMs = 75000
    const ticker = window.setInterval(() => {
      setElapsedSec(Math.floor((performance.now() - start) / 1000))
    }, 500)

    try {
      while (performance.now() - start < maxWaitMs) {
        const remaining = Math.max(5000, maxWaitMs - (performance.now() - start))
        const attempt = await pingApiHealth(Math.min(18000, remaining))
        if (attempt.ok && attempt.data?.status === 'ok') {
          setState('online')
          setLatencyMs(attempt.latencyMs)
          setError(null)
          return
        }
        if (attempt.data?.status === 'degraded') {
          setState('degraded')
          setLatencyMs(attempt.latencyMs)
          setError('API is awake, awaiting backend redeploy for checksum sync.')
          return
        }
        if (performance.now() - start >= maxWaitMs) {
          setState('idle')
          setError('API wake-up timed out. Click again to retry.')
          return
        }
        await new Promise((r) => window.setTimeout(r, 2500))
      }
      setState('idle')
      setError('API wake-up timed out. Click again to retry.')
    } finally {
      window.clearInterval(ticker)
      wakingRef.current = false
    }
  }, [])

  useEffect(() => {
    void checkNow()
  }, [checkNow])

  return (
    <ApiStatusContext.Provider value={{ state, elapsedSec, latencyMs, error, checkNow, wakeApi }}>
      {children}
    </ApiStatusContext.Provider>
  )
}

export function useApiStatus() {
  const ctx = useContext(ApiStatusContext)
  if (!ctx) throw new Error('useApiStatus must be used inside ApiStatusProvider')
  return ctx
}
