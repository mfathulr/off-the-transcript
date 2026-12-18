import { useState } from 'react'
import { Link } from 'react-router-dom'
import { AlertTriangle, ArrowRight, Check, FileDown, Play, PlugZap, RefreshCw, RotateCcw, Wifi } from 'lucide-react'
import { CollapsibleSection } from '@/components/CollapsibleSection'
import { ScoreSpectrum } from '@/components/ResearchCharts'
import { useEngine } from '@/context/EngineContext'
import { useLanguage } from '@/context/LanguageContext'
import { runScreeningInference, type PredictionPayload } from '@/lib/api'
import { getBandCopy, getOutcomeSignal, getSubgroupWarningText } from '@/lib/i18n'
import { modelObservatory } from '@/lib/researchData'
import {
  BAND_META,
  COMPARISON_BASELINE_FORM,
  COMPARISON_MODIFIED_FORM,
  CURRENCY_OPTIONS,
  EMPTY_SCREENING_FORM,
  formatScoreDisplay,
  validateScreeningForm,
  type ScreeningFormValues,
  type ValidatedScreeningPayload,
} from '@/lib/scoring'

type LabTab = 'single' | 'compare' | 'how'

const FIELD_CLS =
  'mt-1.5 min-h-[42px] w-full rounded-[6px] border border-[var(--border-strong)]/60 bg-[var(--surface)] px-3 py-2 text-[14px] text-[var(--text)] focus:border-[var(--focus)] focus:outline-none'

function PredictorFields({
  values,
  onChange,
  idPrefix,
}: {
  values: ScreeningFormValues
  onChange: (key: keyof ScreeningFormValues, val: string) => void
  idPrefix: string
}) {
  const { t } = useLanguage()

  return (
    <div className="space-y-5">
      <div>
        <h3 className="text-[13px] font-semibold text-[var(--accent)]">
          {t('Personal context', 'Konteks personal')}
        </h3>
        <div className="mt-2.5 grid grid-cols-1 gap-3 sm:grid-cols-2">
          <label className="block text-[13px] font-medium text-[var(--text-secondary)]" htmlFor={`${idPrefix}-age`}>
            {t('Age (years)', 'Usia (tahun)')}
            <input
              id={`${idPrefix}-age`}
              type="number"
              min={15}
              max={100}
              step={1}
              placeholder="15–100"
              value={values.Age}
              onChange={(e) => onChange('Age', e.target.value)}
              className={FIELD_CLS}
            />
          </label>
          <label className="block text-[13px] font-medium text-[var(--text-secondary)]" htmlFor={`${idPrefix}-gender`}>
            {t('Gender', 'Jenis kelamin')}
            <select
              id={`${idPrefix}-gender`}
              value={values.Gender}
              onChange={(e) => onChange('Gender', e.target.value)}
              className={FIELD_CLS}
            >
              <option value="">{t('Select gender', 'Pilih jenis kelamin')}</option>
              <option value="Female">{t('Female', 'Perempuan')}</option>
              <option value="Male">{t('Male', 'Laki-laki')}</option>
            </select>
          </label>
          <label className="block text-[13px] font-medium text-[var(--text-secondary)]" htmlFor={`${idPrefix}-family`}>
            {t('Family economic background', 'Kondisi ekonomi keluarga')}
            <select
              id={`${idPrefix}-family`}
              value={values.Family_background}
              onChange={(e) => onChange('Family_background', e.target.value)}
              className={FIELD_CLS}
            >
              <option value="">{t('Select background', 'Pilih latar ekonomi')}</option>
              <option value="Lower Middle class">{t('Lower Middle class', 'Menengah bawah')}</option>
              <option value="Middle class">{t('Middle class', 'Menengah')}</option>
              <option value="Rich class">{t('Rich class', 'Menengah atas')}</option>
            </select>
          </label>
          <label className="block text-[13px] font-medium text-[var(--text-secondary)]" htmlFor={`${idPrefix}-marital`}>
            {t('Marital status', 'Status pernikahan')}
            <select
              id={`${idPrefix}-marital`}
              value={values.Marital_status}
              onChange={(e) => onChange('Marital_status', e.target.value)}
              className={FIELD_CLS}
            >
              <option value="">{t('Select status', 'Pilih status')}</option>
              <option value="Unmarried">{t('Unmarried', 'Belum menikah')}</option>
              <option value="Married">{t('Married', 'Menikah')}</option>
              <option value="Separated">{t('Separated', 'Berpisah')}</option>
            </select>
          </label>
        </div>
      </div>

      <div>
        <h3 className="text-[13px] font-semibold text-[var(--accent)]">
          {t('Academic context', 'Konteks akademik')}
        </h3>
        <div className="mt-2.5 grid grid-cols-1 gap-3 sm:grid-cols-2">
          <label className="block text-[13px] font-medium text-[var(--text-secondary)]" htmlFor={`${idPrefix}-cgpa`}>
            {t('Cumulative GPA (0.00–4.00)', 'IPK Kumulatif (0,00–4,00)')}
            <input
              id={`${idPrefix}-cgpa`}
              type="number"
              min={0}
              max={4}
              step={0.01}
              placeholder="e.g. 3.45"
              value={values.CGPA}
              onChange={(e) => onChange('CGPA', e.target.value)}
              className={FIELD_CLS}
            />
          </label>
          <label className="block text-[13px] font-medium text-[var(--text-secondary)]" htmlFor={`${idPrefix}-sem`}>
            {t('Current semester (0–13)', 'Semester saat ini (0–13)')}
            <input
              id={`${idPrefix}-sem`}
              type="number"
              min={0}
              max={13}
              step={1}
              placeholder="0–13"
              value={values.Current_semester}
              onChange={(e) => onChange('Current_semester', e.target.value)}
              className={FIELD_CLS}
            />
          </label>
        </div>
      </div>

      <div>
        <h3 className="text-[13px] font-semibold text-[var(--accent)]">
          {t('Social & living context', 'Konteks sosial & tempat tinggal')}
        </h3>
        <div className="mt-2.5 grid grid-cols-1 gap-3 sm:grid-cols-2">
          <label className="block text-[13px] font-medium text-[var(--text-secondary)]" htmlFor={`${idPrefix}-rel`}>
            {t('Relationship status', 'Status hubungan')}
            <select
              id={`${idPrefix}-rel`}
              value={values.Relationship_status}
              onChange={(e) => onChange('Relationship_status', e.target.value)}
              className={FIELD_CLS}
            >
              <option value="">{t('Select status', 'Pilih status')}</option>
              <option value="Single">{t('Single', 'Lajang')}</option>
              <option value="In a Relationship">{t('In a Relationship', 'Menjalin Hubungan')}</option>
              <option value="Complicated">{t('Complicated', 'Rumit')}</option>
            </select>
          </label>
          <label className="block text-[13px] font-medium text-[var(--text-secondary)]" htmlFor={`${idPrefix}-friend`}>
            {t('Active friend circle', 'Lingkar pertemanan aktif')}
            <select
              id={`${idPrefix}-friend`}
              value={values.friend_circle}
              onChange={(e) => onChange('friend_circle', e.target.value)}
              className={FIELD_CLS}
            >
              <option value="">{t('Select option', 'Pilih opsi')}</option>
              <option value="Yes">{t('Yes', 'Ya')}</option>
              <option value="No">{t('No', 'Tidak')}</option>
            </select>
          </label>
          <label className="block text-[13px] font-medium text-[var(--text-secondary)]" htmlFor={`${idPrefix}-living`}>
            {t('Living arrangement', 'Pola tempat tinggal')}
            <select
              id={`${idPrefix}-living`}
              value={values.Living_style}
              onChange={(e) => onChange('Living_style', e.target.value)}
              className={FIELD_CLS}
            >
              <option value="">{t('Select arrangement', 'Pilih tempat tinggal')}</option>
              <option value="Family">{t('Family', 'Bersama keluarga')}</option>
              <option value="Bachelor">{t('Bachelor', 'Kos / Mandiri')}</option>
            </select>
          </label>
        </div>
      </div>

      <div>
        <h3 className="text-[13px] font-semibold text-[var(--accent)]">
          {t('Monthly living cost', 'Biaya hidup bulanan')}
        </h3>
        <div className="mt-2.5 grid grid-cols-1 gap-3 sm:grid-cols-2">
          <label className="block text-[13px] font-medium text-[var(--text-secondary)]" htmlFor={`${idPrefix}-currency`}>
            {t('Currency', 'Mata uang')}
            <select
              id={`${idPrefix}-currency`}
              value={values.Cost_currency}
              onChange={(e) => onChange('Cost_currency', e.target.value)}
              className={FIELD_CLS}
            >
              <option value="">{t('Select currency', 'Pilih mata uang')}</option>
              {CURRENCY_OPTIONS.map((opt) => (
                <option key={opt.code} value={opt.code}>
                  {opt.label}
                </option>
              ))}
            </select>
          </label>
          <label className="block text-[13px] font-medium text-[var(--text-secondary)]" htmlFor={`${idPrefix}-cost`}>
            {t('Monthly living cost (non-tuition)', 'Biaya hidup bulanan (non-UKT)')}
            <input
              id={`${idPrefix}-cost`}
              type="number"
              min={0}
              step="any"
              placeholder={t('e.g. 1500000', 'mis. 1500000')}
              value={values.Cost_without_study}
              onChange={(e) => onChange('Cost_without_study', e.target.value)}
              className={FIELD_CLS}
            />
          </label>
        </div>
      </div>
    </div>
  )
}

export function ScreeningLabPage() {
  const { status, elapsedSec, latencyMs, errorMessage, apiBaseUrl, connect, markDisconnected } = useEngine()
  const { lang, t } = useLanguage()
  const [activeTab, setActiveTab] = useState<LabTab>('single')

  // Single Entry state
  const [singleForm, setSingleForm] = useState<ScreeningFormValues>(EMPTY_SCREENING_FORM)
  const [singleRunning, setSingleRunning] = useState(false)
  const [singleError, setSingleError] = useState<string | null>(null)
  const [singleResult, setSingleResult] = useState<{
    prediction: PredictionPayload
    submitted: ValidatedScreeningPayload
  } | null>(null)
  const [singleStale, setSingleStale] = useState(false)
  const [reportName, setReportName] = useState('')
  const [reportUniv, setReportUniv] = useState('')
  const [pdfExporting, setPdfExporting] = useState(false)
  const [pdfDone, setPdfDone] = useState(false)

  // Scenario Comparison state
  const [formA, setFormA] = useState<ScreeningFormValues>(COMPARISON_BASELINE_FORM)
  const [formB, setFormB] = useState<ScreeningFormValues>(COMPARISON_MODIFIED_FORM)
  const [cmpRunning, setCmpRunning] = useState(false)
  const [cmpError, setCmpError] = useState<string | null>(null)
  const [cmpResult, setCmpResult] = useState<{
    predA: PredictionPayload
    predB: PredictionPayload
    featsA: ValidatedScreeningPayload
    featsB: ValidatedScreeningPayload
  } | null>(null)

  const handleSingleChange = (key: keyof ScreeningFormValues, val: string) => {
    setSingleForm((prev) => ({ ...prev, [key]: val }))
    if (singleResult) setSingleStale(true)
  }

  const handleSingleClear = () => {
    setSingleForm(EMPTY_SCREENING_FORM)
    setSingleResult(null)
    setSingleError(null)
    setSingleStale(false)
    setReportName('')
    setReportUniv('')
  }

  const ensureEngineConnected = async (): Promise<boolean> => {
    if (status === 'connected') return true
    return await connect()
  }

  const handleRunSingle = async () => {
    if (singleRunning) return
    const { payload, error } = validateScreeningForm(singleForm)
    if (error || !payload) {
      setSingleResult(null)
      setSingleStale(false)
      setSingleError(error || t('Please check your input values.', 'Mohon periksa kembali nilai input Anda.'))
      return
    }

    setSingleRunning(true)
    setSingleError(null)
    setSingleStale(false)

    const ready = await ensureEngineConnected()
    if (!ready) {
      setSingleRunning(false)
      setSingleResult(null)
      setSingleError(
        t(
          'Could not connect to the FastAPI ML service. Click Connect ML Engine above to retry.',
          'Tidak dapat terhubung ke layanan ML FastAPI. Klik Sambungkan Mesin ML di atas untuk mencoba lagi.',
        ),
      )
      return
    }

    const { data, error: reqErr } = await runScreeningInference(payload, 'custom')
    setSingleRunning(false)

    if (reqErr || !data || !data.prediction) {
      setSingleResult(null)
      if (reqErr?.toLowerCase().includes('reach') || reqErr?.toLowerCase().includes('timed out')) {
        markDisconnected(reqErr)
      }
      setSingleError(reqErr || data?.message || t('Simulation request failed.', 'Permintaan simulasi gagal.'))
      return
    }

    setSingleResult({ prediction: data.prediction, submitted: payload })
  }

  const handleRunComparison = async () => {
    if (cmpRunning) return
    const resAVal = validateScreeningForm(formA)
    const resBVal = validateScreeningForm(formB)
    if (resAVal.error || !resAVal.payload || resBVal.error || !resBVal.payload) {
      setCmpResult(null)
      setCmpError(resAVal.error || resBVal.error || t('Check inputs in both scenarios.', 'Periksa input di kedua skenario.'))
      return
    }

    setCmpRunning(true)
    setCmpError(null)

    const ready = await ensureEngineConnected()
    if (!ready) {
      setCmpRunning(false)
      setCmpResult(null)
      setCmpError(
        t(
          'Could not connect to the FastAPI ML service. Click Connect ML Engine above to retry.',
          'Tidak dapat terhubung ke layanan ML FastAPI. Klik Sambungkan Mesin ML di atas untuk mencoba lagi.',
        ),
      )
      return
    }

    const [callA, callB] = await Promise.all([
      runScreeningInference(resAVal.payload, 'scenario_a'),
      runScreeningInference(resBVal.payload, 'scenario_b'),
    ])
    setCmpRunning(false)

    if (callA.error || callB.error || !callA.data?.prediction || !callB.data?.prediction) {
      setCmpResult(null)
      setCmpError(callA.error || callB.error || t('Comparison failed.', 'Perbandingan skenario gagal.'))
      return
    }

    setCmpResult({
      predA: callA.data.prediction,
      predB: callB.data.prediction,
      featsA: resAVal.payload,
      featsB: resBVal.payload,
    })
  }

  const matchingHoldoutBand = singleResult
    ? modelObservatory.risk_bands.holdout.find((b) => b.band_key === singleResult.prediction.risk_band_key)
    : null
  const singleSubgroupWarn = singleResult
    ? getSubgroupWarningText(singleResult.submitted.Relationship_status, lang)
    : null
  const singleBandCopy = singleResult ? getBandCopy(singleResult.prediction.risk_band_key, lang) : null

  return (
    <div className="w-full px-4 py-8 md:px-6 md:py-10 lg:px-8">
      <div className="max-w-[72ch]">
        <p className="text-[13px] font-semibold text-[var(--accent)]">
          {t('Educational Model Simulation', 'Simulasi Model Edukatif')}
        </p>
        <h1 className="mt-2 text-[32px] font-bold leading-[1.2] text-[var(--text)] md:text-[38px]">
          {t('Student Context Simulator', 'Simulator Konteks Mahasiswa')}
        </h1>
        <p className="mt-3 text-[15px] leading-[1.7] text-[var(--text-secondary)]">
          {t(
            'Evaluate hypothetical student contexts against the frozen, uncalibrated Random Forest model. Use fictional inputs only; nothing is stored or logged.',
            'Evaluasi profil konteks mahasiswa hipotetis pada model Random Forest yang belum terkalibrasi. Gunakan input fiktif saja; tidak ada data yang disimpan.',
          )}
        </p>
      </div>

      {/* On-Demand ML Engine Connection Bar */}
      <section
        aria-label={t('ML API connection control', 'Kontrol koneksi API ML')}
        className="mt-6 flex flex-col gap-4 rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-4 sm:flex-row sm:items-center sm:justify-between md:px-5"
        style={{ boxShadow: 'var(--shadow-sm)' }}
      >
        <div className="flex items-start gap-3">
          <div
            className={[
              'mt-0.5 flex h-10 w-10 shrink-0 items-center justify-center rounded-[8px] border',
              status === 'connected'
                ? 'border-[var(--success)]/35 bg-[var(--success-soft)] text-[var(--success)]'
                : status === 'waking'
                  ? 'border-[var(--warning)]/35 bg-[var(--warning-soft)] text-[var(--warning)]'
                  : 'border-[var(--border)] bg-[var(--surface-subtle)] text-[var(--text-muted)]',
            ].join(' ')}
          >
            {status === 'connected' ? <Wifi className="h-4 w-4" /> : <PlugZap className="h-4 w-4" />}
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2 text-[14px] font-semibold text-[var(--text)]">
              <span>
                {status === 'connected'
                  ? t('ML Inference Engine Connected', 'Mesin Inferensi ML Terhubung')
                  : status === 'waking'
                    ? t(`Waking ML Inference Engine (${elapsedSec}s)...`, `Menyalakan Mesin Inferensi ML (${elapsedSec}dtk)...`)
                    : status === 'error'
                      ? t('ML Inference Engine Unavailable', 'Mesin Inferensi ML Tidak Tersedia')
                      : t('ML Inference Engine on Standby', 'Mesin Inferensi ML Siaga')}
              </span>
              {latencyMs != null && status === 'connected' ? (
                <span className="rounded-[6px] bg-[var(--success-soft)] px-2 py-0.5 font-mono-num text-[12px] font-medium text-[var(--success)]">
                  {latencyMs} ms
                </span>
              ) : null}
            </div>
            <p className="mt-0.5 text-[13px] text-[var(--text-secondary)]">
              {status === 'connected'
                ? t(
                    `Connected to ${apiBaseUrl}. Ready for Single Entry and Scenario Comparison inference.`,
                    `Terhubung ke ${apiBaseUrl}. Siap menjalankan inferensi Input Tunggal dan Perbandingan Skenario.`,
                  )
                : status === 'waking'
                  ? t(
                      'Free-tier API hosting spins down after inactivity and typically wakes in 30–60 seconds.',
                      'Server API free-tier tertidur saat idle dan biasanya bangun dalam 30–60 detik.',
                    )
                  : errorMessage ||
                    t(
                      `Research charts load statically; click Connect ML Engine to wake the FastAPI scoring service (${apiBaseUrl}).`,
                      `Grafik riset dimuat statis; klik Sambungkan Mesin ML untuk membangunkan layanan skoring FastAPI (${apiBaseUrl}).`,
                    )}
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={() => void connect()}
          disabled={status === 'waking'}
          className={[
            'inline-flex min-h-[44px] shrink-0 items-center justify-center gap-2 rounded-[8px] px-4 py-2 text-[14px] font-semibold transition-colors duration-150',
            status === 'connected'
              ? 'border border-[var(--border-strong)] bg-[var(--surface)] text-[var(--text)] hover:bg-[var(--surface-hover)]'
              : 'bg-[var(--brand-primary)] text-[var(--on-primary)] hover:bg-[var(--brand-primary-hover)] disabled:opacity-60',
          ].join(' ')}
        >
          <RefreshCw className={`h-4 w-4 ${status === 'waking' ? 'animate-spin' : ''}`} aria-hidden="true" />
          {status === 'waking'
            ? t('Waking Engine...', 'Menyalakan...')
            : status === 'connected'
              ? t('Recheck Connection', 'Cek Koneksi Ulang')
              : t('Connect ML Engine', 'Sambungkan Mesin ML')}
        </button>
      </section>

      <div
        role="note"
        className="mt-4 rounded-[10px] border border-[var(--warning)]/35 bg-[var(--warning-soft)] px-4 py-2.5 text-[13px] text-[var(--warning)]"
      >
        {t(
          'This research simulation is not clinically validated and cannot determine whether a person has depression. Use hypothetical inputs only.',
          'Simulasi riset ini tidak tervalidasi secara klinis dan tidak dapat menentukan apakah seseorang mengalami depresi. Gunakan input hipotetis saja.',
        )}
      </div>

      <div
        role="tablist"
        aria-label={t('Screening Lab modes', 'Mode Lab Simulasi')}
        className="mt-7 flex flex-nowrap overflow-x-auto gap-1 border-b border-[var(--border)]"
      >
        {(
          [
            ['single', t('Single Entry', 'Input Tunggal')],
            ['compare', t('Scenario Comparison', 'Perbandingan Skenario')],
            ['how', t('How It Works', 'Cara Kerja')],
          ] as const
        ).map(([key, label]) => (
          <button
            key={key}
            role="tab"
            type="button"
            aria-selected={activeTab === key}
            onClick={() => setActiveTab(key)}
            className={[
              'relative min-h-[44px] shrink-0 whitespace-nowrap px-4 py-2.5 text-[14px] font-medium transition-colors duration-150',
              activeTab === key
                ? 'text-[var(--accent)] font-semibold after:absolute after:bottom-[-1px] after:left-0 after:right-0 after:h-[2px] after:bg-[var(--accent)]'
                : 'text-[var(--text-secondary)] hover:text-[var(--text)]',
            ].join(' ')}
          >
            {label}
          </button>
        ))}
      </div>

      {activeTab === 'single' ? (
        <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-[1.15fr_0.85fr] lg:items-start">
          <div
            className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-4 md:p-6"
            style={{ boxShadow: 'var(--shadow-sm)' }}
          >
            <h2 className="text-[22px] md:text-[24px] font-bold leading-[1.25] text-[var(--text)]">
              {t('Enter all 10 approved predictors', 'Isi 10 prediktor utama')}
            </h2>
            <p className="mt-1 text-[14px] text-[var(--text-secondary)]">
              {t(
                'All fields are validated strictly without silent clamping.',
                'Seluruh kolom divalidasi ketat tanpa pembatasan diam-diam.',
              )}
            </p>

            {singleStale ? (
              <div
                role="status"
                aria-live="polite"
                className="mt-4 rounded-[8px] border border-[var(--warning)]/35 bg-[var(--warning-soft)] px-3.5 py-2.5 text-[13px] text-[var(--warning)]"
              >
                {t(
                  'Inputs changed since the last simulation. Click Run Simulation to refresh the score.',
                  'Input telah berubah sejak simulasi terakhir. Klik Jalankan Simulasi untuk memperbarui skor.',
                )}
              </div>
            ) : null}

            <div className="mt-5">
              <PredictorFields values={singleForm} onChange={handleSingleChange} idPrefix="single" />
            </div>

            <div className="mt-6 flex flex-wrap gap-3">
              <button
                type="button"
                disabled={singleRunning}
                onClick={() => void handleRunSingle()}
                className="inline-flex min-h-[44px] flex-1 items-center justify-center gap-2 rounded-[8px] bg-[var(--brand-primary)] px-5 py-2.5 text-[14px] font-semibold text-[var(--on-primary)] hover:bg-[var(--brand-primary-hover)] disabled:opacity-60 transition-colors duration-150"
              >
                <Play className="h-4 w-4" aria-hidden="true" />
                {singleRunning ? t('Evaluating...', 'Mengevaluasi...') : t('Run Simulation', 'Jalankan Simulasi')}
              </button>
              <button
                type="button"
                disabled={singleRunning}
                onClick={handleSingleClear}
                className="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-[8px] border border-[var(--border-strong)] bg-[var(--surface)] px-4 py-2.5 text-[14px] font-medium text-[var(--text)] hover:bg-[var(--surface-hover)] disabled:opacity-60 transition-colors duration-150"
              >
                <RotateCcw className="h-4 w-4" aria-hidden="true" />
                {t('Clear Inputs', 'Kosongkan Input')}
              </button>
            </div>
          </div>

          <div
            className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-4 md:p-6 lg:sticky lg:top-20"
            style={{ boxShadow: 'var(--shadow-sm)' }}
          >
            <h2 className="text-[22px] font-bold leading-[1.25] text-[var(--text)]">
              {t('Model output & interpretation', 'Hasil model & interpretasi')}
            </h2>
            <div className="my-4 border-t border-[var(--border)]" />

            <div aria-live="polite">
              {singleRunning ? (
                <div className="rounded-[10px] border border-[var(--border)] bg-[var(--surface-subtle)] p-5 text-[14px] text-[var(--text-secondary)]">
                  <div className="flex items-center gap-2 font-medium text-[var(--text)]">
                    <RefreshCw className="h-4 w-4 animate-spin text-[var(--accent)]" />
                    {status === 'waking'
                      ? t(
                          `Waking ML API (${elapsedSec}s) and preparing frozen Random Forest...`,
                          `Menyalakan API ML (${elapsedSec}dtk) dan menyiapkan Random Forest...`,
                        )
                      : t(
                          'Evaluating hypothetical context via POST /api/demo/inference...',
                          'Mengevaluasi konteks hipotetis melalui POST /api/demo/inference...',
                        )}
                  </div>
                </div>
              ) : singleError ? (
                <div
                  role="alert"
                  className="rounded-[10px] border border-[var(--danger)]/40 bg-[var(--danger-soft)] p-4 text-[14px] text-[var(--danger)]"
                >
                  <div className="font-semibold">{t('Simulation could not run', 'Simulasi tidak dapat dijalankan')}</div>
                  <p className="mt-1">{singleError}</p>
                  <button
                    type="button"
                    onClick={() => void handleRunSingle()}
                    className="mt-3 inline-flex min-h-[44px] items-center gap-1.5 rounded-[8px] border border-[var(--danger)]/40 bg-[var(--surface)] px-3.5 py-2 text-[13px] font-semibold text-[var(--danger)]"
                  >
                    <RefreshCw className="h-3.5 w-3.5" /> {t('Retry Simulation', 'Coba Simulasi Ulang')}
                  </button>
                </div>
              ) : singleResult ? (
                <div className="space-y-4">
                  <ScoreSpectrum
                    probability={singleResult.prediction.probability}
                    probabilityPercent={singleResult.prediction.probability_percent}
                    bandKey={singleResult.prediction.risk_band_key}
                    lowerCutoffPercent={singleResult.prediction.lower_cutoff_percent}
                    elevatedCutoffPercent={singleResult.prediction.elevated_cutoff_percent}
                  />

                  <p className="text-[14px] leading-[1.65] text-[var(--text-secondary)]">
                    {singleBandCopy?.description}
                  </p>

                  {matchingHoldoutBand ? (
                    <CollapsibleSection
                      id="lab-holdout-context"
                      variant="editorial"
                      headingLevel="h3"
                      title={t('Observed holdout cohort in this band (n=893)', 'Data holdout tercatat di zona ini (n=893)')}
                      badge={`${matchingHoldoutBand.observed_yes_percent.toFixed(1)}% Yes`}
                      badgeVariant="status"
                      defaultOpen
                    >
                      <p className="text-[13px] text-[var(--text-secondary)]">
                        <span className="font-mono-num font-semibold text-[var(--text)]">
                          {matchingHoldoutBand.yes_count} / {matchingHoldoutBand.n}
                        </span>{' '}
                        {t(
                          `holdout records (${matchingHoldoutBand.observed_yes_percent.toFixed(1)}%) carried Depression=Yes (${matchingHoldoutBand.share_percent.toFixed(1)}% of holdout cohort).`,
                          `catatan holdout (${matchingHoldoutBand.observed_yes_percent.toFixed(1)}%) berlabel Depression=Yes (${matchingHoldoutBand.share_percent.toFixed(1)}% dari kohort holdout).`,
                        )}
                      </p>
                    </CollapsibleSection>
                  ) : null}

                  {singleSubgroupWarn ? (
                    <div
                      role="alert"
                      className="rounded-[10px] border border-[var(--warning)]/40 bg-[var(--warning-soft)] p-3.5 text-[13px] text-[var(--warning)]"
                    >
                      <div className="flex items-center gap-1.5 font-semibold">
                        <AlertTriangle className="h-4 w-4 shrink-0" aria-hidden="true" />
                        {t('Subgroup reliability caveat', 'Catatan reliabilitas subgrup')}
                      </div>
                      <p className="mt-1 leading-relaxed">{singleSubgroupWarn}</p>
                    </div>
                  ) : null}

                  <CollapsibleSection
                    id="lab-pdf-export"
                    variant="editorial"
                    headingLevel="h3"
                    title={t('Export 1-page PDF summary', 'Ekspor ringkasan PDF 1 halaman')}
                    badge={lang === 'id' ? 'Bahasa ID · Lokal' : 'English · Local'}
                    defaultOpen
                  >
                    <p className="mb-3 text-[13px] text-[var(--text-secondary)]">
                      {t(
                        'Optional header fields generated locally as a 1-page English PDF matching your active language; zero persistence.',
                        'Kolom header opsional dibuat lokal sebagai PDF 1 halaman berbahasa Indonesia mengikuti bahasa aktif; tanpa penyimpanan.',
                      )}
                    </p>
                    <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
                      <label className="block text-[12px] font-medium text-[var(--text-secondary)]" htmlFor="pdf-name">
                        {t('Name', 'Nama')}
                        <input
                          id="pdf-name"
                          type="text"
                          placeholder={t('Enter name (optional)', 'Masukkan nama (opsional)')}
                          value={reportName}
                          onChange={(e) => setReportName(e.target.value)}
                          className={FIELD_CLS}
                        />
                      </label>
                      <label className="block text-[12px] font-medium text-[var(--text-secondary)]" htmlFor="pdf-univ">
                        {t('University', 'Universitas')}
                        <input
                          id="pdf-univ"
                          type="text"
                          placeholder={t('Enter university (optional)', 'Masukkan universitas (opsional)')}
                          value={reportUniv}
                          onChange={(e) => setReportUniv(e.target.value)}
                          className={FIELD_CLS}
                        />
                      </label>
                    </div>
                    <button
                      type="button"
                      disabled={pdfExporting}
                      onClick={() => {
                        setPdfExporting(true)
                        void import('@/lib/pdfReport')
                          .then(({ downloadSimulationReportPdf }) => {
                            downloadSimulationReportPdf({
                              participantName: reportName,
                              universityName: reportUniv,
                              features: singleResult.submitted,
                              prediction: singleResult.prediction,
                              lang,
                            })
                            setPdfDone(true)
                            window.setTimeout(() => setPdfDone(false), 3000)
                          })
                          .finally(() => setPdfExporting(false))
                      }}
                      className="mt-3 inline-flex min-h-[44px] w-full items-center justify-center gap-2 rounded-[8px] border border-[var(--border-strong)] bg-[var(--surface)] px-4 py-2 text-[14px] font-semibold text-[var(--text)] hover:border-[var(--accent)] hover:bg-[var(--surface-hover)] disabled:opacity-60 transition-colors duration-150"
                    >
                      {pdfDone ? (
                        <Check className="h-4 w-4 text-[var(--success)]" aria-hidden="true" />
                      ) : (
                        <FileDown className="h-4 w-4 text-[var(--accent)]" aria-hidden="true" />
                      )}
                      {pdfExporting
                        ? t('Preparing PDF...', 'Menyiapkan PDF...')
                        : pdfDone
                          ? t('PDF downloaded', 'PDF berhasil diunduh')
                          : t('Download PDF Report', 'Unduh Laporan PDF')}
                    </button>
                  </CollapsibleSection>

                  <div className="flex flex-wrap items-center justify-between gap-2 pt-1 text-[12px] text-[var(--text-muted)]">
                    <span>
                      Model v{modelObservatory.version} · {t('Uncalibrated Random Forest', 'Random Forest belum terkalibrasi')}
                    </span>
                    <Link
                      to="/observatory?tab=responsible-ai"
                      className="inline-flex min-h-[44px] items-center gap-1 font-semibold text-[var(--accent)] no-underline hover:underline"
                    >
                      {t('Read Responsible AI limits', 'Baca batasan Etika AI')}
                      <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                    </Link>
                  </div>
                </div>
              ) : (
                <div className="space-y-4">
                  <div className="rounded-[10px] border border-[var(--border)] bg-[var(--surface-subtle)] p-4">
                    <div className="text-[14px] font-semibold text-[var(--text)]">
                      {t('No score computed yet', 'Belum ada skor yang dihitung')}
                    </div>
                    <p className="mt-1 text-[13.5px] leading-relaxed text-[var(--text-secondary)]">
                      {t(
                        'Complete all 10 predictors on the left and click Run Simulation to evaluate a hypothetical student context against the frozen Random Forest model.',
                        'Lengkapi seluruh 10 prediktor di sebelah kiri lalu klik Jalankan Simulasi untuk mengevaluasi profil mahasiswa hipotetis.',
                      )}
                    </p>
                  </div>
                  <div>
                    <div
                      className="flex h-2.5 w-full overflow-hidden rounded-full opacity-80"
                      role="img"
                      aria-label={t('Three-zone research score bands reference', 'Referensi zona skor riset tiga zona')}
                    >
                      <div className="h-full w-[20%] bg-[var(--band-lower)]" />
                      <div className="h-full w-[15%] bg-[var(--band-gray)]" />
                      <div className="h-full w-[65%] bg-[var(--band-elevated)]" />
                    </div>
                    <div className="mt-1.5 flex justify-between font-mono-num text-[11px] text-[var(--text-muted)]">
                      <span>0%</span>
                      <span>{t('Lower < 20%', 'Rendah < 20%')}</span>
                      <span>{t('Gray 20–<35%', 'Abu-abu 20–<35%')}</span>
                      <span>{t('Elevated >= 35%', 'Tinggi >= 35%')}</span>
                      <span>100%</span>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      ) : null}

      {activeTab === 'compare' ? (
        <div className="mt-6 space-y-6">
          <p className="max-w-[74ch] text-[15px] text-[var(--text-secondary)]">
            {t(
              'Compare two hypothetical contexts through the same inference endpoint. Differences illustrate model sensitivity to changed inputs, never real-world causal effects.',
              'Bandingkan dua konteks hipotetis melalui endpoint inferensi yang sama. Selisih skor hanya menggambarkan sensitivitas model terhadap perubahan input, bukan efek kausal.',
            )}
          </p>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <CollapsibleSection id="lab-cmp-a" title={t('Scenario A: Baseline', 'Skenario A: Baseline')} badge={t('10 predictors', '10 prediktor')} defaultOpen>
              <PredictorFields
                values={formA}
                onChange={(k, v) => setFormA((prev) => ({ ...prev, [k]: v }))}
                idPrefix="cmp-a"
              />
            </CollapsibleSection>
            <CollapsibleSection id="lab-cmp-b" title={t('Scenario B: Modified', 'Skenario B: Dimodifikasi')} badge={t('10 predictors', '10 prediktor')} defaultOpen>
              <PredictorFields
                values={formB}
                onChange={(k, v) => setFormB((prev) => ({ ...prev, [k]: v }))}
                idPrefix="cmp-b"
              />
            </CollapsibleSection>
          </div>

          <button
            type="button"
            disabled={cmpRunning}
            onClick={() => void handleRunComparison()}
            className="inline-flex min-h-[44px] items-center gap-2 rounded-[8px] bg-[var(--brand-primary)] px-5 py-2.5 text-[14px] font-semibold text-[var(--on-primary)] hover:bg-[var(--brand-primary-hover)] disabled:opacity-60 transition-colors duration-150"
          >
            <Play className="h-4 w-4" aria-hidden="true" />
            {cmpRunning ? t('Comparing scenarios...', 'Membandingkan...') : t('Run Scenario Comparison', 'Jalankan Perbandingan')}
          </button>

          <div aria-live="polite">
            {cmpError ? (
              <div
                role="alert"
                className="rounded-[10px] border border-[var(--danger)]/40 bg-[var(--danger-soft)] p-4 text-[14px] text-[var(--danger)]"
              >
                {cmpError}
              </div>
            ) : cmpResult ? (
              <ComparisonResultPanel
                predA={cmpResult.predA}
                predB={cmpResult.predB}
                featsA={cmpResult.featsA}
                featsB={cmpResult.featsB}
              />
            ) : null}
          </div>
        </div>
      ) : null}

      {activeTab === 'how' ? (
        <div className="mt-6 space-y-4">
          <CollapsibleSection
            id="lab-how-model"
            title={t('Uncalibrated Random Forest & 3-Zone Policy', 'Random Forest Belum Terkalibrasi & Kebijakan 3-Zona')}
            summary={t(
              'Why native tree-ensemble probabilities were retained alongside <0.20 / 0.20–<0.35 / >=0.35 bands.',
              'Alasan mempertahankan probabilitas asli tree-ensemble beserta zona <0,20 / 0,20–<0,35 / >=0,35.',
            )}
            badge="Frozen v1.0.0"
            defaultOpen
          >
            <p className="max-w-[75ch] text-[15px] leading-[1.7] text-[var(--text-secondary)]">
              {t(
                'Submitted predictors pass through a frozen Scikit-learn pipeline (200 entropy trees, min_samples_split=10) trained exclusively on the 3,571-row training split. Native tree-ensemble scores yielded lower Brier loss (0.1715 holdout; 0.1671 OOF) than post-hoc sigmoid or isotonic calibration, while remaining uncalibrated statistical estimates rather than validated individual probabilities.',
                'Prediktor yang dikirim melewati pipeline Scikit-learn terkunci (200 pohon entropy, min_samples_split=10) yang dilatih khusus pada 3.571 data latih. Skor asli menghasilkan Brier loss lebih rendah (0,1715 holdout; 0,1671 OOF) dibanding kalibrasi sigmoid maupun isotonic, namun tetap berstatus estimasi statistik belum terkalibrasi.',
              )}
            </p>
          </CollapsibleSection>
          <CollapsibleSection
            id="lab-how-privacy"
            title={t('Hybrid Delivery & Zero-Storage Privacy', 'Delivery Hybrid & Privasi Tanpa Penyimpanan')}
            summary={t(
              'Static edge research storytelling paired with zero-persistence on-demand inference.',
              'Narasi riset statis di edge dipadukan dengan inferensi on-demand tanpa menyimpan data.',
            )}
            badge={t('Zero persistence', 'Nol penyimpanan')}
            defaultOpen={false}
          >
            <p className="max-w-[75ch] text-[15px] leading-[1.7] text-[var(--text-secondary)]">
              {t(
                'All exploratory statistics, charts, and evaluation benchmarks ship statically from verified aggregate JSON exports. Only live Screening Lab inference calls the FastAPI backend. Inputs exist solely in browser memory, are never written to localStorage or cookies, and PDF summaries render locally on your device.',
                'Seluruh statistik eksploratif, grafik, dan benchmark evaluasi dimuat statis dari JSON agregat terverifikasi. Hanya simulasi langsung di Lab Simulasi yang memanggil backend FastAPI. Input hanya ada di memori browser dan laporan PDF dirender lokal.',
              )}
            </p>
          </CollapsibleSection>
        </div>
      ) : null}
    </div>
  )
}

function ComparisonResultPanel({
  predA,
  predB,
  featsA,
  featsB,
}: {
  predA: PredictionPayload
  predB: PredictionPayload
  featsA: ValidatedScreeningPayload
  featsB: ValidatedScreeningPayload
}) {
  const { lang, t } = useLanguage()
  const fmtA = formatScoreDisplay(predA.probability, predA.probability_percent, predA.risk_band_key, undefined, undefined, lang)
  const fmtB = formatScoreDisplay(predB.probability, predB.probability_percent, predB.risk_band_key, undefined, undefined, lang)
  const sigA = getOutcomeSignal(predA.risk_band_key, predA.probability, predA.probability_percent, lang)
  const sigB = getOutcomeSignal(predB.risk_band_key, predB.probability, predB.probability_percent, lang)
  const deltaPp = Number((predB.probability_percent - predA.probability_percent).toFixed(1))
  const sign = deltaPp >= 0 ? '+' : ''
  const metaA = BAND_META[predA.risk_band_key]
  const metaB = BAND_META[predB.risk_band_key]
  const copyA = getBandCopy(predA.risk_band_key, lang)
  const copyB = getBandCopy(predB.risk_band_key, lang)
  const warn =
    getSubgroupWarningText(featsA.Relationship_status, lang) ||
    getSubgroupWarningText(featsB.Relationship_status, lang)

  const changedRows = (Object.keys(featsA) as Array<keyof ValidatedScreeningPayload>)
    .filter((k) => featsA[k] !== featsB[k])
    .map((k) => ({ key: k, a: String(featsA[k]), b: String(featsB[k]) }))

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <div
          className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5"
          style={{ boxShadow: 'var(--shadow-sm)' }}
        >
          <div className="text-[12px] font-medium text-[var(--text-muted)]">
            {t('Scenario A probability', 'Probabilitas Skenario A')}
          </div>
          <div className="mt-1 font-mono-num text-[32px] font-bold leading-[1.15] text-[var(--text)]">
            {fmtA.displayText}
          </div>
          <span
            style={{
              backgroundColor: metaA.pillBgVar,
              color: metaA.pillTextVar,
              borderColor: metaA.pillBorderVar,
            }}
            className="mt-2 inline-block rounded-[6px] border px-2.5 py-0.5 text-[12px] font-semibold"
          >
            {copyA.shortLabel}
          </span>
          <div className="mt-2 text-[12px] text-[var(--text-secondary)]">
            <div>{sigA.zoneVerdict}</div>
            <div className="font-mono-num text-[11px] text-[var(--text-muted)]">@ 0.29: {sigA.binaryVerdict}</div>
          </div>
        </div>

        <div
          className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5"
          style={{ boxShadow: 'var(--shadow-sm)' }}
        >
          <div className="text-[12px] font-medium text-[var(--text-muted)]">
            {t('Scenario B probability', 'Probabilitas Skenario B')}
          </div>
          <div className="mt-1 font-mono-num text-[32px] font-bold leading-[1.15] text-[var(--text)]">
            {fmtB.displayText}
          </div>
          <span
            style={{
              backgroundColor: metaB.pillBgVar,
              color: metaB.pillTextVar,
              borderColor: metaB.pillBorderVar,
            }}
            className="mt-2 inline-block rounded-[6px] border px-2.5 py-0.5 text-[12px] font-semibold"
          >
            {copyB.shortLabel}
          </span>
          <div className="mt-2 text-[12px] text-[var(--text-secondary)]">
            <div>{sigB.zoneVerdict}</div>
            <div className="font-mono-num text-[11px] text-[var(--text-muted)]">@ 0.29: {sigB.binaryVerdict}</div>
          </div>
        </div>

        <div
          className="rounded-[12px] border border-[var(--accent)]/35 bg-[var(--accent-soft)] p-5"
          style={{ boxShadow: 'var(--shadow-sm)' }}
        >
          <div className="text-[12.5px] font-medium text-[var(--accent-on-soft)]">
            {t('Model sensitivity delta', 'Selisih sensitivitas model')}
          </div>
          <div className="mt-1 font-mono-num text-[32px] font-bold leading-[1.15] text-[var(--accent-on-soft)]">
            {sign}
            {deltaPp.toFixed(1)} pp
          </div>
          <div className="mt-2 text-[12px] text-[var(--text-secondary)]">
            {predA.risk_band_key !== predB.risk_band_key
              ? `${copyA.shortLabel.split(' ')[0]} → ${copyB.shortLabel.split(' ')[0]} · ${t('Non-causal sensitivity', 'Sensitivitas non-kausal')}`
              : `${t('Remains in', 'Tetap di zona')} ${copyA.shortLabel.split(' ')[0]} · ${t('Non-causal sensitivity', 'Sensitivitas non-kausal')}`}
          </div>
        </div>
      </div>

      {changedRows.length > 0 ? (
        <CollapsibleSection
          id="lab-cmp-diff"
          headingLevel="h3"
          title={t('Changed predictor breakdown', 'Rincian prediktor yang diubah')}
          badge={`${changedRows.length} ${t('changed', 'diubah')}`}
          defaultOpen
        >
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-[13px]">
              <thead>
                <tr className="border-b border-[var(--border)] bg-[var(--surface-subtle)] text-[12px] font-semibold text-[var(--text)]">
                  <th className="px-4 py-2.5">{t('Changed predictor', 'Prediktor diubah')}</th>
                  <th className="px-4 py-2.5">{t('Scenario A', 'Skenario A')}</th>
                  <th className="px-4 py-2.5">{t('Scenario B', 'Skenario B')}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border)]/70">
                {changedRows.map((r) => (
                  <tr key={r.key}>
                    <td className="px-4 py-2.5 font-medium text-[var(--text)]">{r.key.replaceAll('_', ' ')}</td>
                    <td className="px-4 py-2.5 font-mono-num">{r.a}</td>
                    <td className="px-4 py-2.5 font-mono-num font-semibold text-[var(--accent)]">{r.b}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </CollapsibleSection>
      ) : null}

      {warn ? (
        <div
          role="alert"
          className="rounded-[10px] border border-[var(--warning)]/40 bg-[var(--warning-soft)] p-4 text-[13px] text-[var(--warning)]"
        >
          <strong>{t('Subgroup reliability limitation:', 'Keterbatasan reliabilitas subgrup:')}</strong> {warn}
        </div>
      ) : null}
    </div>
  )
}
