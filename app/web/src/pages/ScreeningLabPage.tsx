import { useEffect, useState } from 'react'
import { AlertTriangle, RefreshCw, ShieldAlert } from 'lucide-react'
import { DescriptiveSpectrum } from '@/components/ResearchCharts'
import { useApiStatus } from '@/context/ApiStatusContext'
import { useLanguage } from '@/context/LanguageContext'
import { fetchSyntheticBehavior } from '@/lib/api'
import { SYNTHETIC_EXAMPLES, observatory } from '@/lib/researchData'

const PROFILE_COPY_ID: Record<
  string,
  { name: string; subtitle: string; rangeLabel: string; context: Record<string, string> }
> = {
  danu_lower_single: {
    name: 'Contoh A — Danu (Sintetis)',
    subtitle: 'Lajang, tinggal bersama keluarga, IPK 3,85, memiliki lingkar pertemanan aktif',
    rangeLabel: 'Rentang Deskriptif < 0,20 (< 20%)',
    context: {
      Akademik: 'Semester 8 · IPK 3,85',
      Sosial: 'Lajang · Lingkar teman aktif',
      Hunian: 'Bersama keluarga · 5.000 BDT/bln',
    },
  },
  maya_middle_band: {
    name: 'Contoh B — Maya (Sintetis)',
    subtitle: 'Lajang, tinggal bersama keluarga, IPK 3,55, latar belakang ekonomi menengah',
    rangeLabel: 'Rentang Deskriptif 0,20–0,35 (20%–35%)',
    context: {
      Akademik: 'Semester 4 · IPK 3,55',
      Sosial: 'Lajang · Lingkar teman aktif',
      Hunian: 'Bersama keluarga · 8.000 BDT/bln',
    },
  },
  sari_elevated_band: {
    name: 'Contoh C — Sari (Sintetis)',
    subtitle: 'Lajang, hunian mandiri, IPK 2,75, tanpa lingkar pertemanan dekat',
    rangeLabel: 'Rentang Deskriptif >= 0,35 (>= 35%)',
    context: {
      Akademik: 'Semester 5 · IPK 2,75',
      Sosial: 'Lajang · Tanpa lingkar teman dekat',
      Hunian: 'Hunian mandiri · 15.000 BDT/bln',
    },
  },
  amira_in_relationship: {
    name: 'Contoh D — Amira (Sintetis · Audit Subgrup)',
    subtitle: 'Menjalin hubungan, tinggal bersama keluarga, IPK 3,40, lingkar pertemanan aktif',
    rangeLabel: 'Rentang Deskriptif < 0,20 (< 20%)',
    context: {
      Akademik: 'Semester 4 · IPK 3,40',
      Sosial: 'Menjalin hubungan · Lingkar teman aktif',
      Hunian: 'Bersama keluarga · 9.000 BDT/bln',
    },
  },
}

export function ScreeningLabPage() {
  const { lang, t } = useLanguage()
  const { state: apiState, elapsedSec, wakeApi } = useApiStatus()
  const [selectedId, setSelectedId] = useState<string>(SYNTHETIC_EXAMPLES[0].id)
  const [liveVerifiedId, setLiveVerifiedId] = useState<string | null>(null)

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

  return (
    <div className="w-full px-4 py-8 md:px-6 md:py-10 lg:px-8">
      <div className="max-w-[74ch]">
        <p className="text-[13px] font-semibold text-[var(--accent)]">
          {t(
            'Behavior Explorer · Predefined Synthetic Profiles',
            'Eksplorasi Model · Profil Sintetis Terdefinisi',
          )}
        </p>
        <h1 className="mt-2 text-[30px] font-bold leading-[1.2] tracking-[-0.02em] text-[var(--text)] md:text-[36px]">
          {t('Synthetic Model Behavior Explorer', 'Eksplorasi Perilaku Model Sintetis')}
        </h1>
        <p className="mt-3 text-[15px] leading-[1.7] text-[var(--text-secondary)]">
          {t(
            'Personalized depression screening and arbitrary personal input are intentionally disabled. Select one of four fictional student profiles below to inspect how the final sigmoid-calibrated Random Forest responds across different social and academic contexts.',
            'Skrining depresi personal dan pengajuan data pribadi sembarang sengaja dinonaktifkan. Pilih salah satu dari empat profil mahasiswa fiktif di bawah untuk melihat bagaimana model akhir Random Forest terkalibrasi sigmoid merespons variasi konteks sosial dan akademik.',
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
                : apiState === 'waking' || apiState === 'checking' || apiState === 'degraded'
                  ? 'bg-[var(--warning)] animate-pulse'
                  : 'bg-[var(--text-muted)]',
            ].join(' ')}
            aria-hidden="true"
          />
          <span>
            {apiState === 'online'
              ? liveVerifiedId === selectedId
                ? t(
                    'Connected to live Render API (synthetic profile verified via /api/demo/behavior).',
                    'Terhubung ke API Render live (profil sintetis terverifikasi lewat /api/demo/behavior).',
                  )
                : t('Connected to live Render API.', 'Terhubung ke API Render live.')
              : apiState === 'waking'
                ? t(
                    `Waking idle Render Free API (${elapsedSec}s)... Precomputed verified examples remain visible below.`,
                    `Sedang mengaktifkan API Render Free (${elapsedSec} dtk)... Contoh terverifikasi tetap tampil di bawah.`,
                  )
                : apiState === 'degraded'
                  ? t(
                      'Render API is awake (checksum sync pending redeploy). Showing verified static examples.',
                      'API Render aktif (menunggu redeploy sinkronisasi checksum). Menampilkan contoh terverifikasi.',
                    )
                  : t(
                      'Render Free API is currently idle. Showing verified precomputed examples—click to wake the live API.',
                      'API Render Free sedang siaga/idle. Menampilkan contoh terverifikasi—klik untuk mengaktifkan API live.',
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

      {/* Non-Clinical & Synthetic Distinction Notice */}
      <div className="mt-4 rounded-[12px] border border-[var(--border)] bg-[var(--surface-subtle)] p-4">
        <div className="flex items-start gap-3">
          <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-[var(--accent)]" aria-hidden="true" />
          <div className="text-[13.5px] leading-[1.6] text-[var(--text-secondary)]">
            <strong className="text-[var(--text)]">
              {t('Synthetic Examples Only — Not Survey Observations:', 'Hanya Contoh Sintetis — Bukan Observasi Survei:')}
            </strong>{' '}
            {t(
              'These profiles are fictional illustrations of model output behavior on the recorded survey outcome. Descriptive probability ranges (0.20 and 0.35) are not clinical thresholds, never classify anyone as safe or depressed, and must never guide treatment or referrals.',
              'Profil ini adalah ilustrasi fiktif atas perilaku keluaran model terhadap luaran survei tercatat. Rentang probabilitas deskriptif (0,20 dan 0,35) bukan ambang klinis, tidak mengklasifikasikan siapa pun sebagai aman atau depresi, dan tidak boleh digunakan untuk rekomendasi perawatan atau rujukan.',
            )}
          </div>
        </div>
      </div>

      <div className="mt-8 grid grid-cols-1 gap-8 lg:grid-cols-[0.95fr_1.05fr]">
        {/* Left: Predefined Synthetic Profile Selector */}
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
                  <span className="text-[14.5px] font-semibold text-[var(--text)]">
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

        {/* Right: Model Behavior Output & Limitations */}
        <div className="space-y-5">
          <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
            <p className="text-[12px] font-semibold uppercase tracking-wide text-[var(--text-muted)]">
              {t('Model Output on Recorded Survey Outcome', 'Keluaran Model pada Luaran Survei Tercatat')}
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
    </div>
  )
}
