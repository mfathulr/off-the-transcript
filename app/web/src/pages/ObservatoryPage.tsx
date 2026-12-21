import { useSearchParams } from 'react-router-dom'
import { AlertTriangle } from 'lucide-react'
import {
  CalibrationReliabilityChart,
  DescriptiveBandsChart,
  FeatureAblationChart,
  LearningCurveChart,
  ModelDiscriminationChart,
  PermutationImportanceChart,
  RegularizationSweepChart,
} from '@/components/ResearchCharts'
import { useLanguage } from '@/context/LanguageContext'
import { humanizeFamilyName, humanizeFeatureName, observatory, researchManifest } from '@/lib/researchData'

type ObsTab = 'modeling' | 'evaluation' | 'explainability' | 'limitations'

export function ObservatoryPage() {
  const { t } = useLanguage()
  const [searchParams, setSearchParams] = useSearchParams()
  const rawTab = searchParams.get('tab') as ObsTab | null
  const activeTab: ObsTab =
    rawTab && ['modeling', 'evaluation', 'explainability', 'limitations'].includes(rawTab)
      ? rawTab
      : 'modeling'

  const setTab = (tab: ObsTab) => setSearchParams({ tab }, { replace: true })

  const complete = observatory.repeated_nested_cv.complete_procedure
  const rfCand = observatory.repeated_nested_cv.candidates.find((c) => c.family === 'rf_regularized')
  const hist = observatory.historical_v1_holdout
  const sub = observatory.subgroup_limitations.relationship_dependency
  const zeroPos = observatory.subgroup_limitations.zero_positive_intersection
  const finalModel = observatory.final_research_model

  const tabs: Array<{ key: ObsTab; label: string }> = [
    { key: 'modeling', label: t('3. Modeling & Experiments', '3. Pemodelan & Eksperimen') },
    { key: 'evaluation', label: t('4. Evaluation & Calibration', '4. Evaluasi & Kalibrasi') },
    { key: 'explainability', label: t('5. Explainability & Failures', '5. Penjelasan & Kegagalan') },
    { key: 'limitations', label: t('7. Limitations & Methodology', '7. Batasan & Metodologi') },
  ]

  return (
    <div className="w-full px-4 py-8 md:px-6 md:py-10 lg:px-8">
      <div className="max-w-[74ch]">
        <p className="text-[13px] font-semibold text-[var(--accent)]">
          {t(
            `Canonical Research Observatory · Schema ${observatory.schema_version}`,
            `Observatorium Riset Kanonis · Skema ${observatory.schema_version}`,
          )}
        </p>
        <h1 className="mt-2 text-[30px] font-bold leading-[1.2] text-[var(--text)] md:text-[36px]">
          {t('Research Observatory & Evidence', 'Observatorium Riset & Bukti')}
        </h1>
        <p className="mt-3 text-[15px] leading-[1.7] text-[var(--text-secondary)]">
          {t(
            'Complete experimental record across controlled feature ablations, 3×5×3 repeated nested cross-validation, probability calibration, held-out permutation importance, and subgroup failure modes.',
            'Catatan eksperimental lengkap mencakup ablasi fitur terkontrol, 3×5×3 repeated nested cross-validation, kalibrasi probabilitas, kepentingan fitur held-out, dan mode kegagalan subgrup.',
          )}
        </p>
      </div>

      {/* Tabs */}
      <div
        role="tablist"
        aria-label={t('Observatory sections', 'Bagian observatorium')}
        className="mt-6 flex flex-wrap gap-2 border-b border-[var(--border)] pb-3"
      >
        {tabs.map((tab) => {
          const active = activeTab === tab.key
          return (
            <button
              key={tab.key}
              role="tab"
              type="button"
              aria-selected={active}
              onClick={() => setTab(tab.key)}
              className={[
                'min-h-[40px] rounded-[8px] px-3.5 py-2 text-[13.5px] font-medium transition-colors',
                active
                  ? 'bg-[var(--brand-primary)] text-[var(--on-primary)] font-semibold'
                  : 'border border-[var(--border)] bg-[var(--surface)] text-[var(--text-secondary)] hover:text-[var(--text)]',
              ].join(' ')}
            >
              {tab.label}
            </button>
          )
        })}
      </div>

      {/* TAB 1: Modeling & Controlled Experiments */}
      {activeTab === 'modeling' && (
        <div className="mt-8 space-y-8">
          <section className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
            <h2 className="text-[18px] font-semibold text-[var(--text)]">
              {t(
                'Model Discrimination Comparison (3×5×3 Repeated Nested CV, n=3,571)',
                'Perbandingan Diskriminasi Model (3×5×3 Repeated Nested CV, n=3.571)',
              )}
            </h2>
            <p className="mt-1 text-[13.5px] text-[var(--text-secondary)]">
              {t(
                'Regularized Random Forest achieved the highest candidate-specific AP (0.509) and lowest Brier score (0.1673), and was selected by the complete inner-CV procedure.',
                'Regularized Random Forest mencapai AP kandidat tertinggi (0,509) dan Brier score terendah (0,1673), dan dipilih oleh prosedur inner-CV lengkap.',
              )}
            </p>
            <div className="mt-4">
              <ModelDiscriminationChart />
            </div>
          </section>

          <section className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
            <h2 className="text-[18px] font-semibold text-[var(--text)]">
              {t('Feature-Group Ablation (Phase 03, Matched Outer Folds)', 'Ablasi Kelompok Fitur (Fase 03, Outer Fold Sama)')}
            </h2>
            <p className="mt-1 text-[13.5px] text-[var(--text-secondary)]">
              {t(
                'Dropping the social group (Relationship_status + friend_circle) causes the largest AP drop across every model family.',
                'Menghapus kelompok sosial (Relationship_status + friend_circle) menyebabkan penurunan AP terbesar di semua keluarga model.',
              )}
            </p>
            <div className="mt-4">
              <FeatureAblationChart />
            </div>
          </section>

          <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
              <h2 className="text-[16px] font-semibold text-[var(--text)]">
                {t('Learning Curve (RF Regularized, Phase 04)', 'Kurva Pembelajaran (RF Regularized, Fase 04)')}
              </h2>
              <p className="mt-1 text-[13px] text-[var(--text-muted)]">
                {observatory.learning_curve.interpretation}
              </p>
              <div className="mt-4">
                <LearningCurveChart />
              </div>
            </div>

            <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
              <h2 className="text-[16px] font-semibold text-[var(--text)]">
                {t('Regularization Trade-off (Historical v1 RF Sweep)', 'Trade-off Regularisasi (Sweep RF v1 Historis)')}
              </h2>
              <p className="mt-1 text-[13px] text-[var(--text-muted)]">
                {t(
                  'Historical v1 development CV context showing how depth and leaf constraints reduce train-validation AP gap.',
                  'Konteks CV pengembangan v1 historis yang menunjukkan bagaimana batasan kedalaman dan daun menekan celah AP latih-validasi.',
                )}
              </p>
              <div className="mt-4">
                <RegularizationSweepChart />
              </div>
            </div>
          </section>
        </div>
      )}

      {/* TAB 2: Evaluation & Calibration */}
      {activeTab === 'evaluation' && (
        <div className="mt-8 space-y-8">
          <section className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            <div className="rounded-[12px] border border-[var(--accent)]/50 bg-[var(--surface)] p-5">
              <p className="text-[12px] font-semibold uppercase tracking-wide text-[var(--accent)]">
                {t('Primary · Complete Procedure', 'Utama · Prosedur Lengkap')}
              </p>
              <h2 className="mt-1 text-[16px] font-semibold text-[var(--text)]">
                {t('Internal 3×5×3 Repeated Nested CV', 'Repeated Nested CV Internal 3×5×3')}
              </h2>
              <dl className="mt-4 space-y-2 text-[13.5px]">
                <div className="flex justify-between">
                  <dt className="text-[var(--text-muted)]">Average Precision</dt>
                  <dd className="font-mono-num font-bold">{complete.mean_across_repeats.average_precision.toFixed(3)}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-[var(--text-muted)]">ROC-AUC</dt>
                  <dd className="font-mono-num font-bold">{complete.mean_across_repeats.roc_auc.toFixed(3)}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-[var(--text-muted)]">Brier Score</dt>
                  <dd className="font-mono-num font-bold">{complete.mean_across_repeats.brier_score.toFixed(4)}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-[var(--text-muted)]">Brier Skill Score</dt>
                  <dd className="font-mono-num font-bold">{complete.mean_across_repeats.brier_skill_score.toFixed(3)}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-[var(--text-muted)]">Log Loss</dt>
                  <dd className="font-mono-num font-bold">{complete.mean_across_repeats.log_loss.toFixed(4)}</dd>
                </div>
              </dl>
            </div>

            {rfCand && (
              <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
                <p className="text-[12px] font-semibold uppercase tracking-wide text-[var(--text-muted)]">
                  {t('Candidate-Specific', 'Khusus Kandidat')}
                </p>
                <h2 className="mt-1 text-[16px] font-semibold text-[var(--text)]">
                  {humanizeFamilyName(rfCand.family)}
                </h2>
                <dl className="mt-4 space-y-2 text-[13.5px]">
                  <div className="flex justify-between">
                    <dt className="text-[var(--text-muted)]">Average Precision</dt>
                    <dd className="font-mono-num font-semibold">{rfCand.mean_across_repeats.average_precision.toFixed(3)}</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-[var(--text-muted)]">ROC-AUC</dt>
                    <dd className="font-mono-num font-semibold">{rfCand.mean_across_repeats.roc_auc.toFixed(3)}</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-[var(--text-muted)]">Brier Score</dt>
                    <dd className="font-mono-num font-semibold">{rfCand.mean_across_repeats.brier_score.toFixed(4)}</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-[var(--text-muted)]">Brier Skill Score</dt>
                    <dd className="font-mono-num font-semibold">{rfCand.mean_across_repeats.brier_skill_score.toFixed(3)}</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-[var(--text-muted)]">Log Loss</dt>
                    <dd className="font-mono-num font-semibold">{rfCand.mean_across_repeats.log_loss.toFixed(4)}</dd>
                  </div>
                </dl>
              </div>
            )}

            <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface-subtle)] p-5">
              <p className="text-[12px] font-semibold uppercase tracking-wide text-[var(--text-muted)]">
                {t('Historical Reference Only', 'Referensi Historis Saja')}
              </p>
              <h2 className="mt-1 text-[16px] font-semibold text-[var(--text)]">
                {t(`v1.0 Uncalibrated Holdout (n=${hist.n})`, `Holdout v1.0 Tanpa Kalibrasi (n=${hist.n})`)}
              </h2>
              <dl className="mt-4 space-y-2 text-[13.5px]">
                <div className="flex justify-between">
                  <dt className="text-[var(--text-muted)]">Average Precision</dt>
                  <dd className="font-mono-num">{hist.average_precision.toFixed(4)}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-[var(--text-muted)]">ROC-AUC</dt>
                  <dd className="font-mono-num">{hist.roc_auc.toFixed(4)}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-[var(--text-muted)]">Brier Score</dt>
                  <dd className="font-mono-num">{hist.brier_score.toFixed(4)}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-[var(--text-muted)]">Log Loss</dt>
                  <dd className="font-mono-num">{hist.log_loss.toFixed(4)}</dd>
                </div>
              </dl>
              <p className="mt-3 text-[12px] text-[var(--text-muted)]">{hist.interpretation}</p>
            </div>
          </section>

          <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
              <h2 className="text-[16px] font-semibold text-[var(--text)]">
                {t('Calibration Reliability Curves (Repeat 0)', 'Kurva Reliabilitas Kalibrasi (Repeat 0)')}
              </h2>
              <p className="mt-1 text-[13px] text-[var(--text-muted)]">
                {observatory.calibration.reliability_note}
              </p>
              <div className="mt-4">
                <CalibrationReliabilityChart />
              </div>
            </div>

            <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
              <h2 className="text-[16px] font-semibold text-[var(--text)]">
                {t('Descriptive Probability Bands (<0.20, 0.20–0.35, >=0.35)', 'Pita Probabilitas Deskriptif (<0,20, 0,20–0,35, >=0,35)')}
              </h2>
              <p className="mt-1 text-[13px] text-[var(--text-muted)]">
                {observatory.descriptive_bands.interpretation}
              </p>
              <div className="mt-4">
                <DescriptiveBandsChart />
              </div>
            </div>
          </section>
        </div>
      )}

      {/* TAB 3: Explainability & Failure Modes */}
      {activeTab === 'explainability' && (
        <div className="mt-8 space-y-8">
          <section className="rounded-[12px] border border-[var(--warning)]/40 bg-[var(--warning-soft)] p-5">
            <div className="flex items-start gap-3">
              <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-[var(--warning)]" aria-hidden="true" />
              <div>
                <h2 className="text-[16px] font-semibold text-[var(--text)]">
                  {t(
                    'Principal Subgroup Failure Mode: In a Relationship',
                    'Mode Kegagalan Subgrup Utama: In a Relationship',
                  )}
                </h2>
                <p className="mt-1 text-[14px] leading-[1.65] text-[var(--text-secondary)]">
                  {t(
                    `Across n=${sub.rf_candidate_in_relationship_n} observations in the In a Relationship subgroup (${sub.positive_n} positive survey labels), Random Forest identified ${sub.sensitivity_numerator} positive observations at the fixed 0.50 threshold in each of the ${sub.repeat_count_same_result} repeats. In ${zeroPos.group} (n=${zeroPos.n}), ${zeroPos.positive_n} positive labels were recorded; ${zeroPos.warning}`,
                    `Pada n=${sub.rf_candidate_in_relationship_n} observasi di subgrup In a Relationship (${sub.positive_n} label survei positif), Random Forest mengidentifikasi ${sub.sensitivity_numerator} observasi positif pada ambang tetap 0,50 di setiap dari ${sub.repeat_count_same_result} pengulangan. Pada ${zeroPos.group} (n=${zeroPos.n}), tercatat ${zeroPos.positive_n} label positif; ${zeroPos.warning}`,
                  )}
                </p>
              </div>
            </div>
          </section>

          <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
              <h2 className="text-[16px] font-semibold text-[var(--text)]">
                {t('Held-Out Permutation Importance (RF Candidate)', 'Kepentingan Permutasi Held-Out (Kandidat RF)')}
              </h2>
              <p className="mt-1 text-[13px] text-[var(--text-muted)]">
                {observatory.explainability.rf_permutation.scope}
              </p>
              <div className="mt-4">
                <PermutationImportanceChart />
              </div>
            </div>

            <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
              <h2 className="text-[16px] font-semibold text-[var(--text)]">
                {t('EBM Additive Reference Terms', 'Istilah Referensi Aditif EBM')}
              </h2>
              <p className="mt-1 text-[13px] text-[var(--text-muted)]">
                {observatory.explainability.ebm_reference.scope}
              </p>
              <div className="mt-4 space-y-3">
                {observatory.explainability.ebm_reference.representative_functions.slice(0, 6).map((fn) => (
                  <div
                    key={fn.term}
                    className="rounded-[8px] border border-[var(--border)] bg-[var(--surface-subtle)] p-3"
                  >
                    <div className="flex items-center justify-between text-[13px]">
                      <span className="font-semibold text-[var(--text)]">{humanizeFeatureName(fn.term)}</span>
                      <span className="font-mono-num text-[var(--text-muted)]">
                        mean |score| {fn.importance_mean_abs.toFixed(3)}
                      </span>
                    </div>
                    <div className="mt-2 flex flex-wrap gap-2 text-[12px]">
                      {fn.representative_points.slice(0, 4).map((pt) => (
                        <span
                          key={pt.bin}
                          className="rounded border border-[var(--border)] bg-[var(--surface)] px-2 py-0.5 font-mono-num text-[var(--text-secondary)]"
                        >
                          {pt.bin}: {pt.score >= 0 ? '+' : ''}
                          {pt.score.toFixed(2)}
                        </span>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </section>
        </div>
      )}

      {/* TAB 4: Limitations & Methodology */}
      {activeTab === 'limitations' && (
        <div className="mt-8 space-y-6">
          <section className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
            <h2 className="text-[18px] font-semibold text-[var(--text)]">
              {t('Five Distinct Evaluation Concepts', 'Lima Konsep Evaluasi yang Berbeda')}
            </h2>
            <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3 text-[13.5px] leading-[1.6]">
              <div className="rounded-[8px] border border-[var(--border)] p-4">
                <h3 className="font-semibold text-[var(--text)]">{t('Aggregate Discrimination', 'Diskriminasi Agregat')}</h3>
                <p className="mt-1 text-[var(--text-secondary)]">
                  {t(
                    'ROC-AUC (0.744) and AP (0.503) measure ranking across all development observations, not individual certainty.',
                    'ROC-AUC (0,744) dan AP (0,503) mengukur pemeringkatan di seluruh observasi pengembangan, bukan kepastian individu.',
                  )}
                </p>
              </div>
              <div className="rounded-[8px] border border-[var(--border)] p-4">
                <h3 className="font-semibold text-[var(--text)]">{t('Probability Calibration', 'Kalibrasi Probabilitas')}</h3>
                <p className="mt-1 text-[var(--text-secondary)]">
                  {t(
                    'Sigmoid calibration improved internal Brier score (0.1679) and log loss (0.5012), but external calibration remains untested.',
                    'Kalibrasi sigmoid memperbaiki Brier score internal (0,1679) dan log loss (0,5012), namun kalibrasi eksternal belum diuji.',
                  )}
                </p>
              </div>
              <div className="rounded-[8px] border border-[var(--border)] p-4">
                <h3 className="font-semibold text-[var(--text)]">{t('Subgroup Reliability', 'Reliabilitas Subgrup')}</h3>
                <p className="mt-1 text-[var(--text-secondary)]">
                  {t(
                    'In a Relationship had 0/134 positive detections at 0.50 across all 3 repeats. Aggregate metrics mask subgroup blind spots.',
                    'In a Relationship memiliki 0/134 deteksi positif pada ambang 0,50 di semua 3 pengulangan. Metrik agregat menutupi blind spot subgrup.',
                  )}
                </p>
              </div>
              <div className="rounded-[8px] border border-[var(--border)] p-4">
                <h3 className="font-semibold text-[var(--text)]">{t('Threshold-Dependent Performance', 'Performa Bergantung Ambang')}</h3>
                <p className="mt-1 text-[var(--text-secondary)]">
                  {t(
                    '0.20 and 0.35 are descriptive probability ranges only; positive survey labels also occur below 0.20.',
                    '0,20 dan 0,35 hanyalah rentang probabilitas deskriptif; label survei positif juga muncul di bawah 0,20.',
                  )}
                </p>
              </div>
              <div className="rounded-[8px] border border-[var(--border)] p-4">
                <h3 className="font-semibold text-[var(--text)]">{t('Clinical Applicability', 'Keterterapan Klinis')}</h3>
                <p className="mt-1 text-[var(--text-secondary)]">
                  {t(
                    'External validation: not performed. Outcome is an unverified survey label; prohibited for diagnosis, screening, or referrals.',
                    'Validasi eksternal: belum dilakukan. Luaran adalah label survei yang belum terverifikasi; dilarang untuk diagnosis, skrining, atau rujukan.',
                  )}
                </p>
              </div>
            </div>
          </section>

          <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5 text-[13.5px]">
              <h2 className="text-[16px] font-semibold text-[var(--text)]">
                {t('External Validation & Intended Use', 'Validasi Eksternal & Penggunaan yang Diizinkan')}
              </h2>
              <p className="mt-2 text-[var(--text-secondary)]">
                <strong>{t('External validation:', 'Validasi eksternal:')}</strong> {observatory.external_validation.status}
              </p>
              <p className="mt-2 text-[var(--text-secondary)]">
                <strong>{t('Required before transport:', 'Syarat sebelum transportabilitas:')}</strong> {observatory.external_validation.required}
              </p>
              <p className="mt-2 text-[var(--text-secondary)]">
                <strong>{t('Allowed:', 'Diizinkan:')}</strong> {observatory.intended_use.allowed}
              </p>
              <p className="mt-2 text-[var(--text-secondary)]">
                <strong>{t('Prohibited:', 'Dilarang:')}</strong> {observatory.intended_use.prohibited.join(', ')}
              </p>
            </div>

            <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5 text-[13px]">
              <h2 className="text-[16px] font-semibold text-[var(--text)]">
                {t('Final Research Artifact Provenance', 'Provenans Artefak Riset Akhir')}
              </h2>
              <dl className="mt-3 space-y-2">
                <div className="flex justify-between gap-4">
                  <dt className="text-[var(--text-muted)]">Artifact</dt>
                  <dd className="font-mono-num text-[var(--text)]">models/research_pipeline.joblib</dd>
                </div>
                <div className="flex justify-between gap-4">
                  <dt className="text-[var(--text-muted)]">Family / Calibration</dt>
                  <dd className="font-mono-num text-[var(--text)]">
                    {finalModel.family} / {finalModel.calibration}
                  </dd>
                </div>
                <div className="flex justify-between gap-4">
                  <dt className="text-[var(--text-muted)]">Evaluated on historical holdout</dt>
                  <dd className="font-mono-num font-semibold text-[var(--text)]">
                    {String(finalModel.evaluated_on_historical_holdout)}
                  </dd>
                </div>
                <div className="flex justify-between gap-4">
                  <dt className="text-[var(--text-muted)]">Model SHA-256</dt>
                  <dd className="font-mono-num text-[11.5px] text-[var(--text-secondary)] break-all">
                    {finalModel.model_artifact_sha256}
                  </dd>
                </div>
                <div className="flex justify-between gap-4">
                  <dt className="text-[var(--text-muted)]">Export SHA-256</dt>
                  <dd className="font-mono-num text-[11.5px] text-[var(--text-secondary)] break-all">
                    {researchManifest.export_sha256}
                  </dd>
                </div>
              </dl>
            </div>
          </section>
        </div>
      )}
    </div>
  )
}
