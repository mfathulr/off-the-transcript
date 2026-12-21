import { useState } from 'react'
import { AlertTriangle, ShieldAlert } from 'lucide-react'
import { DescriptiveSpectrum } from '@/components/ResearchCharts'
import { useLanguage } from '@/context/LanguageContext'
import { SYNTHETIC_EXAMPLES, observatory } from '@/lib/researchData'

export function ScreeningLabPage() {
  const { t } = useLanguage()
  const [selectedId, setSelectedId] = useState<string>(SYNTHETIC_EXAMPLES[0].id)

  const selected =
    SYNTHETIC_EXAMPLES.find((item) => item.id === selectedId) ?? SYNTHETIC_EXAMPLES[0]
  const sub = observatory.subgroup_limitations.relationship_dependency

  return (
    <div className="w-full px-4 py-8 md:px-6 md:py-10 lg:px-8">
      <div className="max-w-[74ch]">
        <p className="text-[13px] font-semibold text-[var(--accent)]">
          {t(
            'Synthetic Model Behavior Explorer · Non-Clinical Demonstration',
            'Eksplorasi Perilaku Model Sintetis · Demonstrasi Non-Klinis',
          )}
        </p>
        <h1 className="mt-2 text-[30px] font-bold leading-[1.2] text-[var(--text)] md:text-[36px]">
          {t('Predefined Synthetic Profile Behavior', 'Perilaku Profil Sintetis Terdefinisi')}
        </h1>
        <p className="mt-3 text-[15px] leading-[1.7] text-[var(--text-secondary)]">
          {t(
            'Personalized depression screening and arbitrary personal feature submission are disabled. Select one of four predefined synthetic profiles below to inspect how the final sigmoid-calibrated Random Forest artifact behaves on the recorded Depression=Yes survey outcome.',
            'Skrining depresi personal dan pengajuan fitur pribadi sembarang dinonaktifkan. Pilih salah satu dari empat profil sintetis terdefinisi di bawah untuk melihat perilaku artefak akhir Random Forest terkalibrasi sigmoid pada luaran survei Depression=Yes tercatat.',
          )}
        </p>
      </div>

      {/* Non-Clinical & Synthetic Distinction Notice */}
      <div className="mt-6 rounded-[12px] border border-[var(--border)] bg-[var(--surface-subtle)] p-4">
        <div className="flex items-start gap-3">
          <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-[var(--accent)]" aria-hidden="true" />
          <div className="text-[13.5px] leading-[1.6] text-[var(--text-secondary)]">
            <strong className="text-[var(--text)]">
              {t('Synthetic Profiles Only — Not Survey Observations:', 'Hanya Profil Sintetis — Bukan Observasi Survei:')}
            </strong>{' '}
            {t(
              'These profiles are fictional examples created to illustrate model output behavior. Descriptive probability ranges (0.20 and 0.35) are not clinical thresholds, do not classify anyone as safe or depressed, and must never be used to recommend treatment or referrals.',
              'Profil ini adalah contoh fiktif untuk mengilustrasikan perilaku keluaran model. Rentang probabilitas deskriptif (0,20 dan 0,35) bukan ambang klinis, tidak mengklasifikasikan siapa pun sebagai aman atau depresi, dan tidak boleh digunakan untuk merekomendasikan perawatan atau rujukan.',
            )}
          </div>
        </div>
      </div>

      <div className="mt-8 grid grid-cols-1 gap-8 lg:grid-cols-[0.95fr_1.05fr]">
        {/* Left: Predefined Synthetic Profile Selector */}
        <div className="space-y-3">
          <h2 className="text-[16px] font-semibold text-[var(--text)]">
            {t('Select a Synthetic Example Profile', 'Pilih Profil Contoh Sintetis')}
          </h2>
          {SYNTHETIC_EXAMPLES.map((example) => {
            const active = example.id === selected.id
            return (
              <button
                key={example.id}
                type="button"
                onClick={() => setSelectedId(example.id)}
                className={[
                  'w-full rounded-[12px] border p-4 text-left transition-colors',
                  active
                    ? 'border-[var(--accent)] bg-[var(--accent-soft)]/35'
                    : 'border-[var(--border)] bg-[var(--surface)] hover:border-[var(--border-strong)]',
                ].join(' ')}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-[14.5px] font-semibold text-[var(--text)]">{example.name}</span>
                  <span className="font-mono-num text-[13px] font-semibold text-[var(--accent)]">
                    {example.probabilityPercent.toFixed(1)}%
                  </span>
                </div>
                <p className="mt-1 text-[13px] text-[var(--text-secondary)]">{example.subtitle}</p>
                <dl className="mt-2.5 grid grid-cols-1 gap-1 text-[12px] text-[var(--text-muted)] sm:grid-cols-3">
                  {Object.entries(example.context).map(([k, v]) => (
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
              {t('Model Behavior on Recorded Survey Outcome', 'Perilaku Model pada Luaran Survei Tercatat')}
            </p>
            <div className="mt-2 flex flex-wrap items-baseline justify-between gap-2">
              <h2 className="text-[20px] font-bold text-[var(--text)]">{selected.name}</h2>
              <span className="font-mono-num text-[28px] font-bold text-[var(--accent)]">
                {selected.probabilityPercent.toFixed(1)}%
              </span>
            </div>
            <p className="mt-1 text-[13px] font-medium text-[var(--text-secondary)]">
              {selected.descriptiveRangeLabel}
            </p>

            <div className="mt-4">
              <DescriptiveSpectrum probabilityPercent={selected.probabilityPercent} />
            </div>

            {selected.subgroupWarning ? (
              <div className="mt-4 rounded-[10px] border border-[var(--warning)]/40 bg-[var(--warning-soft)] p-4">
                <div className="flex items-start gap-2.5">
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-[var(--warning)]" aria-hidden="true" />
                  <p className="text-[13px] leading-[1.6] text-[var(--text-secondary)]">
                    {selected.subgroupWarning}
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
                    'Internal 3×5×3 complete-procedure nested CV: AP 0.503, ROC-AUC 0.744, Brier 0.1679, BSS 0.146, Log loss 0.5012.',
                    'Nested CV internal 3×5×3 prosedur lengkap: AP 0,503, ROC-AUC 0,744, Brier 0,1679, BSS 0,146, Log loss 0,5012.',
                  )}
                </li>
                <li>
                  {t(
                    `Subgroup failure mode: Among ${sub.positive_n} positive survey observations in the In a Relationship subgroup, Random Forest identified 0 at 0.50 in each repeat.`,
                    `Mode kegagalan subgrup: Di antara ${sub.positive_n} observasi survei positif pada subgrup In a Relationship, Random Forest mendeteksi 0 kasus pada ambang 0,50 di setiap pengulangan.`,
                  )}
                </li>
                <li>
                  {t(
                    'Positive survey labels also occur below 0.20, and no external evaluation has been performed.',
                    'Label survei positif juga muncul di bawah 0,20, dan belum ada evaluasi eksternal yang dilakukan.',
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
