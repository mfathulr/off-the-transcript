import type { BandKey, ValidatedScreeningPayload } from './scoring'

export const API_BASE_URL = (
  (import.meta.env.VITE_API_BASE_URL as string | undefined) || 'http://127.0.0.1:8000'
).replace(/\/+$/, '')

export const PORTFOLIO_URL = (import.meta.env.VITE_PORTFOLIO_URL as string | undefined)?.trim() || ''
export const REPO_URL =
  (import.meta.env.VITE_REPO_URL as string | undefined)?.trim() ||
  'https://github.com/mfathulr/off-the-transcript'

export interface HealthStatus {
  status: string
  service: string
  research_status: string
}

export interface PredictionPayload {
  probability: number
  probability_percent: number
  risk_band_key: BandKey
  risk_band_label: string
  lower_cutoff_percent: number
  elevated_cutoff_percent: number
  living_cost_currency?: string
  living_cost_input?: number
  living_cost_bdt?: number
  fx_rate_to_bdt?: number
  guidance: string
  subgroup_warning: string | null
  caveats: string[]
}

export interface InferenceResponse {
  status: string
  inference_enabled: boolean
  clinical_diagnosis: false
  prediction: PredictionPayload | null
  profile_id: string | null
  message: string
}

async function fetchWithTimeout(url: string, init: RequestInit, timeoutMs: number): Promise<Response> {
  const controller = new AbortController()
  const timer = window.setTimeout(() => controller.abort(), timeoutMs)
  try {
    return await fetch(url, { ...init, signal: controller.signal })
  } finally {
    window.clearTimeout(timer)
  }
}

export async function pingApiHealth(timeoutMs = 10000): Promise<{ ok: boolean; latencyMs: number; data?: HealthStatus; error?: string }> {
  const start = performance.now()
  try {
    const res = await fetchWithTimeout(`${API_BASE_URL}/api/health`, { method: 'GET' }, timeoutMs)
    const latencyMs = Math.round(performance.now() - start)
    if (!res.ok) {
      return { ok: false, latencyMs, error: `API returned HTTP ${res.status}.` }
    }
    const data = (await res.json()) as HealthStatus
    return { ok: data.status === 'ok', latencyMs, data }
  } catch (err) {
    const latencyMs = Math.round(performance.now() - start)
    const message = err instanceof Error && err.name === 'AbortError' ? 'Connection timed out while waking API.' : 'Unable to reach ML API endpoint.'
    return { ok: false, latencyMs, error: message }
  }
}

/**
 * Designed for Render Free spin-down wake-up (30-60s): retries /api/health until awake or maxWaitMs expires.
 */
export async function wakeMlEngine(
  onTick?: (elapsedSec: number) => void,
  maxWaitMs = 75000,
): Promise<{ ok: boolean; latencyMs: number; data?: HealthStatus; error?: string }> {
  const start = performance.now()
  const ticker = window.setInterval(() => {
    onTick?.(Math.floor((performance.now() - start) / 1000))
  }, 500)

  try {
    while (performance.now() - start < maxWaitMs) {
      const remaining = Math.max(4000, maxWaitMs - (performance.now() - start))
      const attempt = await pingApiHealth(Math.min(18000, remaining))
      if (attempt.ok) {
        return {
          ok: true,
          latencyMs: Math.round(performance.now() - start),
          data: attempt.data,
        }
      }
      if (performance.now() - start >= maxWaitMs) {
        return {
          ok: false,
          latencyMs: Math.round(performance.now() - start),
          error: attempt.error || 'ML API did not wake up in time. Check Render service status or local server.',
        }
      }
      await new Promise((r) => window.setTimeout(r, 2000))
    }
    return {
      ok: false,
      latencyMs: Math.round(performance.now() - start),
      error: 'ML API wake-up timed out. Please retry.',
    }
  } finally {
    window.clearInterval(ticker)
  }
}

export async function runScreeningInference(
  features: ValidatedScreeningPayload,
  profileId = 'custom',
): Promise<{ data: InferenceResponse | null; error: string | null }> {
  try {
    const res = await fetchWithTimeout(
      `${API_BASE_URL}/api/demo/inference`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ profile_id: profileId, features }),
      },
      25000,
    )

    if (!res.ok) {
      let detail = `API returned HTTP ${res.status}.`
      try {
        const errBody = (await res.json()) as { detail?: unknown }
        if (typeof errBody.detail === 'string') {
          detail = errBody.detail
        } else if (Array.isArray(errBody.detail)) {
          const msgs = errBody.detail
            .map((item) =>
              typeof item === 'object' && item !== null && 'msg' in item
                ? String((item as { msg: unknown }).msg).replace(/^Value error,\s*/i, '')
                : '',
            )
            .filter(Boolean)
          if (msgs.length > 0) detail = msgs.join('; ')
        }
      } catch {
        // Fallback to HTTP status message
      }
      return { data: null, error: detail }
    }

    const data = (await res.json()) as InferenceResponse
    return { data, error: null }
  } catch (err) {
    if (err instanceof Error && err.name === 'AbortError') {
      return {
        data: null,
        error: 'Inference request timed out. If the Render API went to sleep, click Connect ML Engine and retry.',
      }
    }
    return {
      data: null,
      error: 'Could not reach the ML inference API. Ensure the FastAPI service is connected.',
    }
  }
}
