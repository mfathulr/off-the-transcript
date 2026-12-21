import { useEffect, useState, type FormEvent } from 'react'
import { AlertTriangle, Play, RefreshCw, RotateCcw, ShieldAlert } from 'lucide-react'
import { DescriptiveSpectrum } from '@/components/ResearchCharts'
import { useApiStatus } from '@/context/ApiStatusContext'
import { useLanguage } from '@/context/LanguageContext'
import {
  fetchCustomScenarioBehavior,
  fetchSyntheticBehavior,
  type HypotheticalScenarioFeatures,
  type SyntheticBehaviorPayload,
} from '@/lib/api'
import { SYNTHETIC_EXAMPLES, observatory } from '@/lib/researchData'

type ExplorerTab = 'presets' | 'custom'
type CurrencyCode = 'USD' | 'IDR' | 'SGD' | 'MYR' | 'EUR' | 'BDT'

const FX_TO_BDT: Record<CurrencyCode, number> = {
  USD: 120.0,
  IDR: 0.0073,
  SGD: 89.0,
  MYR: 27.0,
  EUR: 130.0,
  BDT: 1.0,
}

const DEFAULT_COST_BY_CURRENCY: Record<CurrencyCode, number> = {
  USD: 90,
  IDR: 1500000,
  SGD: 125,
  MYR: 400,
  EUR: 85,
  BDT: 11000,
}

const COST_STEP_BY_CURRENCY: Record<CurrencyCode, number> = {
  USD: 5,
  IDR: 50000,
  SGD: 5,
  MYR: 10,
  EUR: 5,
  BDT: 500,
}

const DEFAULT_CUSTOM_SCENARIO: HypotheticalScenarioFeatures = {
  Gender: 'Female',
  Age: 21,
  Family_background: 'Middle class',
  Relationship_status: 'Single',
  Marital_status: 'Unmarried',
  Living_style: 'Bachelor',
  Current_semester: 5,
  CGPA: 3.15,
  friend_circle: 'Yes',
  Cost_without_study: 11000,
}

const FIELD_CLS =
  'mt-1.5 min-h-11 w-full rounded-[6px] border border-[var(--border-strong)]/60 bg-[var(--surface)] px-3 py-2 text-[14px] text-[var(--text)] focus:border-[var(--focus)] focus:outline-none'

const PROFILE_COPY_ID: Record<
  string,
  { name: string; subtitle: string; rangeLabel: string; context: Record<string, string> }
> = {
  danu_lower_single: {
    name: 'Contoh A: Danu (Sintetis)',
    subtitle: 'Lajang, tinggal bersama keluarga, IPK 3,85, memiliki lingkar pertemanan aktif',
    rangeLabel: 'Rentang Deskriptif < 0,20 (< 20%)',
    context: {
      Akademik: 'Semester 8 · IPK 3,85',
      Sosial: 'Lajang · Lingkar teman aktif',
      Hunian: 'Bersama keluarga · Rp685.000/bln',
    },
  },
  maya_middle_band: {
    name: 'Contoh B: Maya (Sintetis)',
    subtitle: 'Lajang, tinggal bersama keluarga, IPK 3,55, latar belakang ekonomi menengah',
    rangeLabel: 'Rentang Deskriptif 0,20–0,35 (20%–35%)',
    context: {
      Akademik: 'Semester 4 · IPK 3,55',
      Sosial: 'Lajang · Lingkar teman aktif',
      Hunian: 'Bersama keluarga · Rp1.096.000/bln',
    },
  },
  sari_elevated_band: {
    name: 'Contoh C: Sari (Sintetis)',
    subtitle: 'Lajang, hunian mandiri, IPK 2,75, tanpa lingkar pertemanan dekat',
    rangeLabel: 'Rentang Deskriptif >= 0,35 (>= 35%)',
    context: {
      Akademik: 'Semester 5 · IPK 2,75',
      Sosial: 'Lajang · Tanpa lingkar teman dekat',
      Hunian: 'Hunian mandiri · Rp2.055.000/bln',
    },
  },
  amira_in_relationship: {
    name: 'Contoh D: Amira (Sintetis · Audit Subgrup)',
    subtitle: 'Menjalin hubungan, tinggal bersama keluarga, IPK 3,40, lingkar pertemanan aktif',
    rangeLabel: 'Rentang Deskriptif < 0,20 (< 20%)',
    context: {
      Akademik: 'Semester 4 · IPK 3,40',
      Sosial: 'Menjalin hubungan · Lingkar teman aktif',
      Hunian: 'Bersama keluarga · Rp1.233.000/bln',
    },
  },
}

export function ScreeningLabPage() {
  const { lang, t } = useLanguage()
  const { state: apiState, elapsedSec, wakeApi } = useApiStatus()
  const [activeTab, setActiveTab] = useState<ExplorerTab>('presets')
  const [selectedId, setSelectedId] = useState<string>(SYNTHETIC_EXAMPLES[0].id)
  const [liveVerifiedId, setLiveVerifiedId] = useState<string | null>(null)

  // Custom hypothetical scenario state
  const [form, setForm] = useState<HypotheticalScenarioFeatures>(DEFAULT_CUSTOM_SCENARIO)
  const [currency, setCurrency] = useState<CurrencyCode>(lang === 'id' ? 'IDR' : 'USD')
  const [costAmount, setCostAmount] = useState<number>(
    lang === 'id' ? DEFAULT_COST_BY_CURRENCY.IDR : DEFAULT_COST_BY_CURRENCY.USD,
  )
  const [currencyTouched, setCurrencyTouched] = useState(false)
  const [customLoading, setCustomLoading] = useState(false)
  const [customError, setCustomError] = useState<string | null>(null)
  const [customResult, setCustomResult] = useState<SyntheticBehaviorPayload | null>(null)

  useEffect(() => {
    if (currencyTouched) return
    const nextCurrency: CurrencyCode = lang === 'id' ? 'IDR' : 'USD'
    setCurrency(nextCurrency)
    setCostAmount(DEFAULT_COST_BY_CURRENCY[nextCurrency])
  }, [lang, currencyTouched])

  const selected =
    SYNTHETIC_EXAMPLES.find((item) => item.id === selectedId) ?? SYNTHETIC_EXAMPLES[0]
  const sub = observatory.subgroup_limitations.relationship_dependency
  const isId = lang === 'id'
  const selCopy = isId ? PROFILE_COPY_ID[selected.id] : null

  useEffect(() => {
    if (apiState !== 'online' && apiState !== 'degraded') {
      setLiveVerifiedId(null)
      return
    }
    let cancelled = false
    void fetchSyntheticBehavior(selectedId).then((res) => {
      if (!cancelled && res.data?.prediction) {
        setLiveVerifiedId(selectedId)
      }
    })
    return () => {
      cancelled = true
    }
  }, [apiState, selectedId])

  const handleCurrencyChange = (next: CurrencyCode) => {
    setCurrencyTouched(true)
    const currentBdt = costAmount * FX_TO_BDT[currency]
    const converted = currentBdt / FX_TO_BDT[next]
    const rounded =
      next === 'IDR' ? Math.round(converted / 10000) * 10000 : Math.round(converted)
    setCurrency(next)
    setCostAmount(Math.max(0, rounded))
  }

  const handleCustomSubmit = async (e: FormEvent) => {
    e.preventDefault()
    setCustomLoading(true)
    setCustomError(null)
    const costInBdt = Math.min(500000, Math.max(0, Math.round(costAmount * FX_TO_BDT[currency])))
    const res = await fetchCustomScenarioBehavior({
      ...form,
      Cost_without_study: costInBdt,
    })
    setCustomLoading(false)
    if (res.error || !res.data?.prediction) {
      setCustomError(
        res.error ??
          t(
            'Unable to reach the live Render API. Click "Wake Render API" above and try again.',
            'Tidak dapat menghubungi API Render live. Klik "Aktifkan API Render" di atas lalu coba lagi.',
          ),
      )
      return
    }
    setCustomResult(res.data.prediction)
  }

  return (
    <div className="w-full px-4 py-8 md:px-6 md:py-10 lg:px-8">
      <div className="max-w-[74ch]">
        <p className="text-[13px] font-semibold text-[var(--accent)]">
          {t(
            'Behavior Explorer · Synthetic Profiles & Hypothetical Scenarios',
            'Eksplorasi Model · Profil Sintetis & Skenario Hipotetis',
          )}
        </p>
        <h1 className="mt-2 text-[30px] font-bold leading-[1.2] tracking-[-0.02em] text-[var(--text)] md:text-[36px]">
          {t('Model Behavior Explorer', 'Eksplorasi Perilaku Model')}
        </h1>
        <p className="mt-3 text-[15px] leading-[1.7] text-[var(--text-secondary)]">
          {t(
            'Inspect how the final sigmoid-calibrated Random Forest responds across predefined synthetic profiles or your own hypothetical 10-feature scenario via the live Render API. Built strictly for research transparency, never for personal screening or clinical diagnosis.',
            'Amati bagaimana model akhir Random Forest terkalibrasi sigmoid merespons profil sintetis maupun skenario hipotetis 10 fitur melalui API Render live. Dirancang khusus untuk transparansi riset, bukan untuk skrining personal atau diagnosis klinis.',
          )}
        </p>
      </div>

      {/* Live API Connection Strip */}
      <div className="mt-6 flex flex-wrap items-center justify-between gap-3 rounded-[12px] border border-[var(--border)] bg-[var(--surface)] px-4 py-3 text-[13px]">
        <div className="flex items-center gap-2.5 text-[var(--text-secondary)]">
          <span
            className={[
              'h-2.5 w-2.5 rounded-full',
              apiState === 'online'
                ? 'bg-[var(--success)]'
                : apiState === 'waking' || apiState === 'checking'
                  ? 'bg-[var(--warning)] animate-pulse'
                  : apiState === 'degraded'
                    ? 'bg-[var(--warning)]'
                    : 'bg-[var(--text-muted)]',
            ].join(' ')}
            aria-hidden="true"
          />
          <span>
            {apiState === 'online'
              ? liveVerifiedId === selectedId && activeTab === 'presets'
                ? t(
                    'Connected to live Render API (verified via /api/demo/behavior).',
                    'Terhubung ke API Render live (terverifikasi lewat /api/demo/behavior).',
                  )
                : t(
                    'Connected to live Render API. Ready for hypothetical scenario scoring.',
                    'Terhubung ke API Render live. Siap menjalankan skenario hipotetis.',
                  )
              : apiState === 'waking'
                ? t(
                    `Waking idle Render Free API (${elapsedSec}s)...`,
                    `Sedang mengaktifkan API Render Free (${elapsedSec} dtk)...`,
                  )
                : apiState === 'degraded'
                  ? t(
                      'Render API is awake (push latest backend commit to sync checksums).',
                      'API Render aktif (push commit backend terbaru untuk sinkronisasi checksum).',
                    )
                  : t(
                      'Render Free API is currently idle. Click to wake it before running custom scenarios.',
                      'API Render Free sedang siaga/idle. Klik untuk mengaktifkan sebelum menjalankan skenario kustom.',
                    )}
          </span>
        </div>
        {apiState === 'idle' ? (
          <button
            type="button"
            onClick={() => void wakeApi()}
            className="inline-flex min-h-[36px] items-center gap-1.5 rounded-[8px] bg-[var(--brand-primary)] px-3.5 py-1.5 text-[12.5px] font-semibold text-[var(--on-primary)] hover:bg-[var(--brand-primary-hover)] transition-colors cursor-pointer"
          >
            <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
            {t('Wake Render API', 'Aktifkan API Render')}
          </button>
        ) : null}
      </div>

      {/* Non-Clinical & Privacy Notice */}
      <div className="mt-4 rounded-[12px] border border-[var(--border)] bg-[var(--surface-subtle)] p-4">
        <div className="flex items-start gap-3">
          <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-[var(--accent)]" aria-hidden="true" />
          <div className="text-[14px] leading-[1.6] text-[var(--text-secondary)]">
            <strong className="text-[var(--text)]">
              {t('Hypothetical exploration only (zero personal data stored):', 'Hanya eksplorasi hipotetis (tanpa penyimpanan data pribadi):')}
            </strong>{' '}
            {t(
              'Do not enter personal identifiers. Descriptive probability ranges (0.20 and 0.35) are not clinical thresholds, never classify anyone as safe or depressed, and must never guide treatment or referrals.',
              'Jangan masukkan identitas pribadi. Rentang probabilitas deskriptif (0,20 dan 0,35) bukan ambang klinis, tidak mengklasifikasikan siapa pun sebagai aman atau depresi, dan tidak boleh memandu perawatan atau rujukan.',
            )}
          </div>
        </div>
      </div>

      {/* Subtabs */}
      <div
        role="tablist"
        aria-label={t('Behavior explorer modes', 'Mode eksplorasi model')}
        className="mt-6 flex flex-wrap gap-2 border-b border-[var(--border)] pb-3"
      >
        <button
          role="tab"
          type="button"
          aria-selected={activeTab === 'presets'}
          onClick={() => setActiveTab('presets')}
          className={[
            'min-h-10 rounded-[8px] px-4 py-2 text-[14px] font-medium transition-colors cursor-pointer',
            activeTab === 'presets'
              ? 'bg-[var(--brand-primary)] text-[var(--on-primary)] font-semibold'
              : 'border border-[var(--border)] bg-[var(--surface)] text-[var(--text-secondary)] hover:text-[var(--text)]',
          ].join(' ')}
        >
          {t('Synthetic Profiles (4 Presets)', 'Profil Sintetis (4 Contoh)')}
        </button>
        <button
          role="tab"
          type="button"
          aria-selected={activeTab === 'custom'}
          onClick={() => setActiveTab('custom')}
          className={[
            'min-h-10 rounded-[8px] px-4 py-2 text-[14px] font-medium transition-colors cursor-pointer',
            activeTab === 'custom'
              ? 'bg-[var(--brand-primary)] text-[var(--on-primary)] font-semibold'
              : 'border border-[var(--border)] bg-[var(--surface)] text-[var(--text-secondary)] hover:text-[var(--text)]',
          ].join(' ')}
        >
          {t('Custom Hypothetical Scenario (Live API)', 'Skenario Hipotetis Kustom (API Live)')}
        </button>
      </div>

      {/* SUBTAB 1: Predefined Synthetic Profiles */}
      {activeTab === 'presets' && (
        <div className="mt-8 grid grid-cols-1 gap-8 lg:grid-cols-[0.95fr_1.05fr]">
          <div className="space-y-3">
            <h2 className="text-[16px] font-semibold text-[var(--text)]">
              {t('Select a Synthetic Profile', 'Pilih Profil Sintetis')}
            </h2>
            {SYNTHETIC_EXAMPLES.map((example) => {
              const active = example.id === selected.id
              const copy = isId ? PROFILE_COPY_ID[example.id] : null
              const contextMap = copy?.context ?? example.context
              return (
                <button
                  key={example.id}
                  type="button"
                  onClick={() => setSelectedId(example.id)}
                  className={[
                    'w-full rounded-[12px] border p-4 text-left transition-colors cursor-pointer',
                    active
                      ? 'border-[var(--accent)] bg-[var(--accent-soft)]/35'
                      : 'border-[var(--border)] bg-[var(--surface)] hover:border-[var(--border-strong)]',
                  ].join(' ')}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-[15px] font-semibold text-[var(--text)]">
                      {copy?.name ?? example.name}
                    </span>
                    <span className="font-mono-num text-[13px] font-semibold text-[var(--accent)]">
                      {example.probabilityPercent.toFixed(1)}%
                    </span>
                  </div>
                  <p className="mt-1 text-[13px] text-[var(--text-secondary)]">
                    {copy?.subtitle ?? example.subtitle}
                  </p>
                  <dl className="mt-2.5 grid grid-cols-1 gap-1 text-[12px] text-[var(--text-muted)] sm:grid-cols-3">
                    {Object.entries(contextMap).map(([k, v]) => (
                      <div key={k}>
                        <dt className="font-medium">{k}</dt>
                        <dd>{v}</dd>
                      </div>
                    ))}
                  </dl>
                </button>
              )
            })}
          </div>

          <div className="space-y-5">
            <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
              <p className="text-[12px] font-medium text-[var(--text-muted)]">
                {t('Model output on recorded survey outcome', 'Keluaran model pada luaran survei tercatat')}
              </p>
              <div className="mt-2 flex flex-wrap items-baseline justify-between gap-2">
                <h2 className="text-[20px] font-bold text-[var(--text)]">
                  {selCopy?.name ?? selected.name}
                </h2>
                <span className="font-mono-num text-[28px] font-bold text-[var(--accent)]">
                  {selected.probabilityPercent.toFixed(1)}%
                </span>
              </div>
              <p className="mt-1 text-[13px] font-medium text-[var(--text-secondary)]">
                {selCopy?.rangeLabel ?? selected.descriptiveRangeLabel}
              </p>

              <div className="mt-4">
                <DescriptiveSpectrum probabilityPercent={selected.probabilityPercent} />
              </div>

              {selected.subgroupWarning ? (
                <div className="mt-4 rounded-[10px] border border-[var(--warning)]/40 bg-[var(--warning-soft)] p-4">
                  <div className="flex items-start gap-2.5">
                    <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-[var(--warning)]" aria-hidden="true" />
                    <p className="text-[13px] leading-[1.6] text-[var(--text-secondary)]">
                      {t(
                        selected.subgroupWarning,
                        'Batasan subgrup utama: Di antara 134 observasi berlabel survei positif pada subgrup In a Relationship, Random Forest mendeteksi 0 kasus pada ambang deskriptif tetap 0,50 di seluruh 3 pengulangan. Nilai skor rendah pada subgrup ini mencerminkan perilaku model dan tidak boleh ditafsirkan sebagai ketiadaan tekanan psikologis.',
                      )}
                    </p>
                  </div>
                </div>
              ) : null}

              <div className="mt-4 border-t border-[var(--border)] pt-4 text-[13px] leading-[1.6] text-[var(--text-secondary)]">
                <p className="font-semibold text-[var(--text)]">
                  {t('Research Limitations (Always Applicable)', 'Batasan Riset (Selalu Berlaku)')}
                </p>
                <ul className="mt-2 list-disc space-y-1.5 pl-5">
                  <li>
                    {t(
                      'Internal validation performance: AP 0.503, ROC-AUC 0.744, Brier 0.1679, BSS 0.146, Log loss 0.5012.',
                      'Performa validasi internal: AP 0,503, ROC-AUC 0,744, Brier 0,1679, BSS 0,146, Log loss 0,5012.',
                    )}
                  </li>
                  <li>
                    {t(
                      `Subgroup blind spot: Among ${sub.positive_n} positive survey observations in the In a Relationship subgroup, Random Forest detected 0 at 0.50 across all ${sub.repeat_count_same_result} repeats.`,
                      `Titik lemah subgrup: Di antara ${sub.positive_n} observasi survei positif pada subgrup In a Relationship, Random Forest mendeteksi 0 kasus pada ambang 0,50 di seluruh ${sub.repeat_count_same_result} pengulangan.`,
                    )}
                  </li>
                  <li>
                    {t(
                      'Positive survey labels also occur below 0.20, and independent external validation has not been performed.',
                      'Label survei positif juga muncul di bawah 0,20, dan validasi eksternal independen belum dilakukan.',
                    )}
                  </li>
                </ul>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* SUBTAB 2: Custom Hypothetical Scenario (Live API) */}
      {activeTab === 'custom' && (
        <div className="mt-8 grid grid-cols-1 gap-8 lg:grid-cols-[1.05fr_0.95fr]">
          <form
            onSubmit={handleCustomSubmit}
            className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5 space-y-5"
          >
            <div>
              <h2 className="text-[16px] font-semibold text-[var(--text)]">
                {t('Configure Hypothetical Student Context (10 Predictors)', 'Atur Konteks Mahasiswa Hipotetis (10 Prediktor)')}
              </h2>
              <p className="mt-1 text-[13px] text-[var(--text-muted)]">
                {t(
                  'Submits directly to POST /api/demo/behavior on Render using the final sigmoid-calibrated Random Forest artifact.',
                  'Dikirim langsung ke POST /api/demo/behavior di Render menggunakan artefak akhir Random Forest terkalibrasi sigmoid.',
                )}
              </p>
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <label className="block text-[13px] font-medium text-[var(--text-secondary)]">
                {t('Age (years)', 'Usia (tahun)')}
                <input
                  type="number"
                  min={15}
                  max={100}
                  required
                  value={form.Age}
                  onChange={(e) => setForm((f) => ({ ...f, Age: Number(e.target.value) }))}
                  className={FIELD_CLS}
                />
              </label>

              <label className="block text-[13px] font-medium text-[var(--text-secondary)]">
                {t('Gender', 'Jenis kelamin')}
                <select
                  value={form.Gender}
                  onChange={(e) =>
                    setForm((f) => ({ ...f, Gender: e.target.value as HypotheticalScenarioFeatures['Gender'] }))
                  }
                  className={FIELD_CLS}
                >
                  <option value="Female">{t('Female', 'Perempuan')}</option>
                  <option value="Male">{t('Male', 'Laki-laki')}</option>
                </select>
              </label>

              <label className="block text-[13px] font-medium text-[var(--text-secondary)]">
                {t('Relationship status', 'Status hubungan')}
                <select
                  value={form.Relationship_status}
                  onChange={(e) =>
                    setForm((f) => ({
                      ...f,
                      Relationship_status: e.target.value as HypotheticalScenarioFeatures['Relationship_status'],
                    }))
                  }
                  className={FIELD_CLS}
                >
                  <option value="Single">{t('Single', 'Lajang')}</option>
                  <option value="In a Relationship">{t('In a Relationship', 'Menjalin hubungan')}</option>
                  <option value="Complicated">{t('Complicated', 'Rumit (Complicated)')}</option>
                </select>
              </label>

              <label className="block text-[13px] font-medium text-[var(--text-secondary)]">
                {t('Active friend circle', 'Lingkar pertemanan aktif')}
                <select
                  value={form.friend_circle}
                  onChange={(e) =>
                    setForm((f) => ({
                      ...f,
                      friend_circle: e.target.value as HypotheticalScenarioFeatures['friend_circle'],
                    }))
                  }
                  className={FIELD_CLS}
                >
                  <option value="Yes">{t('Yes', 'Ya')}</option>
                  <option value="No">{t('No', 'Tidak')}</option>
                </select>
              </label>

              <label className="block text-[13px] font-medium text-[var(--text-secondary)]">
                {t('CGPA (0.00 – 4.00)', 'IPK (0,00 – 4,00)')}
                <input
                  type="number"
                  min={0}
                  max={4}
                  step={0.01}
                  required
                  value={form.CGPA}
                  onChange={(e) => setForm((f) => ({ ...f, CGPA: Number(e.target.value) }))}
                  className={FIELD_CLS}
                />
              </label>

              <label className="block text-[13px] font-medium text-[var(--text-secondary)]">
                {t('Current semester (0 – 13)', 'Semester saat ini (0 – 13)')}
                <input
                  type="number"
                  min={0}
                  max={13}
                  required
                  value={form.Current_semester}
                  onChange={(e) => setForm((f) => ({ ...f, Current_semester: Number(e.target.value) }))}
                  className={FIELD_CLS}
                />
              </label>

              <label className="block text-[13px] font-medium text-[var(--text-secondary)]">
                {t('Family economic background', 'Latar belakang ekonomi keluarga')}
                <select
                  value={form.Family_background}
                  onChange={(e) =>
                    setForm((f) => ({
                      ...f,
                      Family_background: e.target.value as HypotheticalScenarioFeatures['Family_background'],
                    }))
                  }
                  className={FIELD_CLS}
                >
                  <option value="Lower Middle class">{t('Lower Middle class', 'Menengah bawah')}</option>
                  <option value="Middle class">{t('Middle class', 'Menengah')}</option>
                  <option value="Rich class">{t('Rich class', 'Menengah atas')}</option>
                </select>
              </label>

              <label className="block text-[13px] font-medium text-[var(--text-secondary)]">
                {t('Marital status', 'Status pernikahan')}
                <select
                  value={form.Marital_status}
                  onChange={(e) =>
                    setForm((f) => ({
                      ...f,
                      Marital_status: e.target.value as HypotheticalScenarioFeatures['Marital_status'],
                    }))
                  }
                  className={FIELD_CLS}
                >
                  <option value="Unmarried">{t('Unmarried', 'Belum menikah')}</option>
                  <option value="Married">{t('Married', 'Menikah')}</option>
                  <option value="Separated">{t('Separated', 'Berpisah')}</option>
                </select>
              </label>

              <label className="block text-[13px] font-medium text-[var(--text-secondary)]">
                {t('Living arrangement', 'Jenis tempat tinggal')}
                <select
                  value={form.Living_style}
                  onChange={(e) =>
                    setForm((f) => ({
                      ...f,
                      Living_style: e.target.value as HypotheticalScenarioFeatures['Living_style'],
                    }))
                  }
                  className={FIELD_CLS}
                >
                  <option value="Bachelor">{t('Bachelor / Independent', 'Mandiri / Kos')}</option>
                  <option value="Family">{t('Living with family', 'Bersama keluarga')}</option>
                </select>
              </label>

              <div className="block text-[13px] font-medium text-[var(--text-secondary)]">
                <span>{t('Monthly living cost', 'Biaya hidup bulanan')}</span>
                <div className="mt-1.5 flex gap-2">
                  <select
                    aria-label={t('Currency', 'Mata uang')}
                    value={currency}
                    onChange={(e) => handleCurrencyChange(e.target.value as CurrencyCode)}
                    className="min-h-11 w-[92px] shrink-0 rounded-[6px] border border-[var(--border-strong)]/60 bg-[var(--surface)] px-2.5 py-2 text-[14px] text-[var(--text)] focus:border-[var(--focus)] focus:outline-none"
                  >
                    <option value="USD">USD</option>
                    <option value="IDR">IDR</option>
                    <option value="SGD">SGD</option>
                    <option value="MYR">MYR</option>
                    <option value="EUR">EUR</option>
                    <option value="BDT">BDT</option>
                  </select>
                  <input
                    type="number"
                    min={0}
                    step={COST_STEP_BY_CURRENCY[currency]}
                    required
                    value={costAmount}
                    onChange={(e) => setCostAmount(Number(e.target.value))}
                    className="min-h-11 w-full rounded-[6px] border border-[var(--border-strong)]/60 bg-[var(--surface)] px-3 py-2 text-[14px] text-[var(--text)] focus:border-[var(--focus)] focus:outline-none"
                  />
                </div>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-3 pt-2">
              <button
                type="submit"
                disabled={customLoading}
                className="inline-flex min-h-[44px] items-center gap-2 rounded-[8px] bg-[var(--brand-primary)] px-5 py-2.5 text-[14px] font-semibold text-[var(--on-primary)] hover:bg-[var(--brand-primary-hover)] disabled:opacity-60 transition-colors cursor-pointer"
              >
                <Play className="h-4 w-4" aria-hidden="true" />
                {customLoading
                  ? t('Scoring via Render API...', 'Menghitung lewat API Render...')
                  : t('Run Hypothetical Scenario', 'Jalankan Skenario Hipotetis')}
              </button>
              <button
                type="button"
                onClick={() => {
                  const defaultCurr: CurrencyCode = lang === 'id' ? 'IDR' : 'USD'
                  setForm(DEFAULT_CUSTOM_SCENARIO)
                  setCurrency(defaultCurr)
                  setCostAmount(DEFAULT_COST_BY_CURRENCY[defaultCurr])
                  setCurrencyTouched(false)
                  setCustomResult(null)
                  setCustomError(null)
                }}
                className="inline-flex min-h-[44px] items-center gap-1.5 rounded-[8px] border border-[var(--border-strong)] bg-[var(--surface)] px-4 py-2 text-[13.5px] font-medium text-[var(--text)] hover:bg-[var(--surface-hover)] transition-colors cursor-pointer"
              >
                <RotateCcw className="h-4 w-4" aria-hidden="true" />
                {t('Reset', 'Reset')}
              </button>
            </div>

            {customError ? (
              <div className="rounded-[8px] border border-[var(--danger)]/40 bg-[var(--danger-soft)] p-3 text-[13px] text-[var(--danger)]">
                {customError}
              </div>
            ) : null}
          </form>

          {/* Live API Output Panel */}
          <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
            <p className="text-[12px] font-medium text-[var(--text-muted)]">
              {t('Live Render API response', 'Respons API Render live')}
            </p>
            {customResult ? (
              <div className="mt-3 space-y-4">
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <h3 className="text-[18px] font-bold text-[var(--text)]">
                    {t('Hypothetical Scenario Output', 'Keluaran Skenario Hipotetis')}
                  </h3>
                  <span className="font-mono-num text-[28px] font-bold text-[var(--accent)]">
                    {customResult.probability_percent.toFixed(1)}%
                  </span>
                </div>
                <p className="text-[13px] font-medium text-[var(--text-secondary)]">
                  {customResult.descriptive_range_label}
                </p>
                <DescriptiveSpectrum probabilityPercent={customResult.probability_percent} />

                {customResult.subgroup_warning ? (
                  <div className="rounded-[10px] border border-[var(--warning)]/40 bg-[var(--warning-soft)] p-4">
                    <div className="flex items-start gap-2.5">
                      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-[var(--warning)]" aria-hidden="true" />
                      <p className="text-[13px] leading-[1.6] text-[var(--text-secondary)]">
                        {customResult.subgroup_warning}
                      </p>
                    </div>
                  </div>
                ) : null}

                <div className="border-t border-[var(--border)] pt-3 text-[12px] text-[var(--text-muted)] space-y-1">
                  <p>
                    {t(
                      'Output reflects calibrated Random Forest behavior on the recorded survey outcome, not a clinical screening or personal risk verdict.',
                      'Keluaran mencerminkan perilaku Random Forest terkalibrasi pada luaran survei tercatat, bukan skrining klinis atau penilaian risiko pribadi.',
                    )}
                  </p>
                </div>
              </div>
            ) : (
              <div className="mt-4 rounded-[10px] border border-dashed border-[var(--border-strong)]/60 bg-[var(--surface-subtle)] p-6 text-center text-[13.5px] text-[var(--text-secondary)]">
                {t(
                  'Adjust the 10 hypothetical context predictors on the left and click "Run Hypothetical Scenario" to score live via the Render API.',
                  'Ubah 10 prediktor konteks hipotetis di sebelah kiri lalu klik "Jalankan Skenario Hipotetis" untuk menghitung skor live melalui API Render.',
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
