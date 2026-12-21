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

export interface SyntheticBehaviorPayload {
  probability: number
  probability_percent: number
  descriptive_range_key: 'lower' | 'middle' | 'elevated'
  descriptive_range_label: string
  boundaries: number[]
  synthetic_profile: boolean
  model_artifact: string
  explanation: string
  subgroup_warning: string | null
  caveats: string[]
}

export interface SyntheticBehaviorResponse {
  status: string
  inference_enabled: boolean
  personalized_screening_enabled: false
  clinical_diagnosis: false
  prediction: SyntheticBehaviorPayload | null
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

export async function pingApiHealth(
  timeoutMs = 6000,
): Promise<{ ok: boolean; latencyMs: number; data?: HealthStatus; error?: string }> {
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
    const message =
      err instanceof Error && err.name === 'AbortError'
        ? 'Connection timed out while checking observatory API.'
        : 'Unable to reach observatory API endpoint.'
    return { ok: false, latencyMs, error: message }
  }
}

export interface HypotheticalScenarioFeatures {
  Gender: 'Female' | 'Male'
  Age: number
  Family_background: 'Lower Middle class' | 'Middle class' | 'Rich class'
  Relationship_status: 'Single' | 'In a Relationship' | 'Complicated'
  Marital_status: 'Unmarried' | 'Married' | 'Separated'
  Living_style: 'Bachelor' | 'Family'
  Current_semester: number
  CGPA: number
  friend_circle: 'No' | 'Yes'
  Cost_without_study: number
}

export async function fetchSyntheticBehavior(
  profileId: string,
): Promise<{ data: SyntheticBehaviorResponse | null; error: string | null }> {
  try {
    const res = await fetchWithTimeout(
      `${API_BASE_URL}/api/demo/behavior`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ profile_id: profileId }),
      },
      10000,
    )
    if (!res.ok) {
      return { data: null, error: `API returned HTTP ${res.status}.` }
    }
    const data = (await res.json()) as SyntheticBehaviorResponse
    return { data, error: null }
  } catch (err) {
    return {
      data: null,
      error: err instanceof Error ? err.message : 'Unable to reach observatory API.',
    }
  }
}

export async function fetchCustomScenarioBehavior(
  features: HypotheticalScenarioFeatures,
): Promise<{ data: SyntheticBehaviorResponse | null; error: string | null }> {
  try {
    const res = await fetchWithTimeout(
      `${API_BASE_URL}/api/demo/behavior`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ features }),
      },
      25000,
    )
    if (!res.ok) {
      let detail = `API returned HTTP ${res.status}.`
      try {
        const body = (await res.json()) as { detail?: string }
        if (body?.detail) detail = String(body.detail)
      } catch {
        // ignore parse error
      }
      return { data: null, error: detail }
    }
    const data = (await res.json()) as SyntheticBehaviorResponse
    return { data, error: null }
  } catch (err) {
    return {
      data: null,
      error:
        err instanceof Error && err.name === 'AbortError'
          ? 'Request timed out. The Render Free API may be waking up. Please retry.'
          : err instanceof Error
            ? err.message
            : 'Unable to reach Render API.',
    }
  }
}
