import { createContext, useCallback, useContext, useState, type ReactNode } from 'react'
import { API_BASE_URL, wakeMlEngine, type HealthStatus } from '@/lib/api'

export type EngineState = 'disconnected' | 'waking' | 'connected' | 'error'

interface EngineContextValue {
  status: EngineState
  elapsedSec: number
  latencyMs: number | null
  health: HealthStatus | null
  errorMessage: string | null
  apiBaseUrl: string
  connect: () => Promise<boolean>
  markDisconnected: (reason?: string) => void
}

const EngineContext = createContext<EngineContextValue | null>(null)

export function EngineProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<EngineState>('disconnected')
  const [elapsedSec, setElapsedSec] = useState(0)
  const [latencyMs, setLatencyMs] = useState<number | null>(null)
  const [health, setHealth] = useState<HealthStatus | null>(null)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)

  const connect = useCallback(async () => {
    setStatus('waking')
    setElapsedSec(0)
    setErrorMessage(null)
    const result = await wakeMlEngine((sec) => setElapsedSec(sec), 75000)
    if (result.ok) {
      setStatus('connected')
      setLatencyMs(result.latencyMs)
      setHealth(result.data ?? null)
      setErrorMessage(null)
      return true
    }
    setStatus('error')
    setLatencyMs(null)
    setErrorMessage(result.error || 'Unable to connect to ML API.')
    return false
  }, [])

  const markDisconnected = useCallback((reason?: string) => {
    setStatus(reason ? 'error' : 'disconnected')
    setLatencyMs(null)
    setErrorMessage(reason ?? null)
  }, [])

  return (
    <EngineContext.Provider
      value={{
        status,
        elapsedSec,
        latencyMs,
        health,
        errorMessage,
        apiBaseUrl: API_BASE_URL,
        connect,
        markDisconnected,
      }}
    >
      {children}
    </EngineContext.Provider>
  )
}

export function useEngine(): EngineContextValue {
  const ctx = useContext(EngineContext)
  if (!ctx) throw new Error('useEngine must be used inside EngineProvider')
  return ctx
}
