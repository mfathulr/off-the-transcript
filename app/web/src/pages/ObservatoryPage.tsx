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
    { key: 'modeling', label: t('Model Benchmarks', 'Komparasi Model') },
    { key: 'evaluation', label: t('Calibration & Bands', 'Kalibrasi & Rentang') },
    { key: 'explainability', label: t('Explainability & Audits', 'Interpretabilitas & Audit') },
    { key: 'limitations', label: t('Governance & Scope', 'Tata Kelola & Batasan') },
  ]

  return (
    <div className="w-full px-4 py-8 md:px-6 md:py-10 lg:px-8">
      <div className="max-w-[74ch]">
        <p className="text-[13px] font-semibold text-[var(--accent)]">
          {t(
            'Technical Dossier · Model Evaluation & Governance',
            'Dossier Teknis · Evaluasi & Tata Kelola Model',
          )}
        </p>
        <h1 className="mt-2 text-[30px] font-bold leading-[1.2] tracking-[-0.02em] text-[var(--text)] md:text-[36px]">
          {t('Model Dossier & Empirical Evidence', 'Dossier Model & Bukti Empiris')}
        </h1>
        <p className="mt-3 text-[15px] leading-[1.7] text-[var(--text-secondary)]">
          {t(
            'End-to-end modeling evidence across six candidate families, feature-group ablations, 3×5×3 repeated nested cross-validation, probability calibration, held-out permutation importance, and subgroup error audits.',
            'Bukti pemodelan menyeluruh mencakup enam keluarga model kandidat, ablasi kelompok fitur, repeated nested cross-validation 3×5×3, kalibrasi probabilitas, kepentingan fitur held-out, serta audit kesalahan subgrup.',
          )}
        </p>
      </div>

      {/* Tabs */}
      <div
        role="tablist"
        aria-label={t('Model dossier sections', 'Bagian dossier model')}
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

      {/* TAB 1: Model Benchmarks */}
      {activeTab === 'modeling' && (
        <div className="mt-8 space-y-8">
          <section className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
            <h2 className="text-[18px] font-semibold text-[var(--text)]">
              {t(
                'Model-Family Discrimination Benchmark (3×5×3 Repeated Nested CV, n = 3,571)',
                'Komparasi Diskriminasi Keluarga Model (Repeated Nested CV 3×5×3, n = 3.571)',
              )}
            </h2>
            <p className="mt-1 text-[13.5px] leading-[1.6] text-[var(--text-secondary)]">
              {t(
                'Regularized Random Forest achieved the strongest candidate-level Average Precision (0.509) and Brier score (0.1673), and was consistently selected by the inner cross-validation procedure.',
                'Regularized Random Forest menghasilkan Average Precision kandidat terbaik (0,509) dan Brier score terendah (0,1673), serta konsisten terpilih oleh prosedur validasi silang internal.',
              )}
            </p>
            <div className="mt-4">
              <ModelDiscriminationChart />
            </div>
          </section>

          <section className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
            <h2 className="text-[18px] font-semibold text-[var(--text)]">
              {t(
                'Feature-Group Ablation (Matched Cross-Validation Folds)',
                'Ablasi Kelompok Fitur (Fold Validasi Silang Setara)',
              )}
            </h2>
            <p className="mt-1 text-[13.5px] leading-[1.6] text-[var(--text-secondary)]">
              {t(
                'Removing the social-context group (relationship status and friend circle) produces the largest drop in Average Precision across every tested model family.',
                'Menghapus kelompok konteks sosial (status hubungan dan lingkar pertemanan) menyebabkan penurunan Average Precision terbesar di seluruh keluarga model yang diuji.',
              )}
            </p>
            <div className="mt-4">
              <FeatureAblationChart />
            </div>
          </section>

          <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
              <h2 className="text-[16px] font-semibold text-[var(--text)]">
                {t('Sample-Size Learning Curve (Regularized Random Forest)', 'Kurva Pembelajaran Ukuran Sampel (Random Forest Teregularisasi)')}
              </h2>
              <p className="mt-1 text-[13px] leading-[1.6] text-[var(--text-muted)]">
                {t(
                  'Validation AP stabilizes smoothly as training size grows on a single training-side split; no absolute performance ceiling is assumed.',
                  'AP validasi stabil seiring bertambahnya ukuran sampel latih pada satu pembagian data latih; tidak menyiratkan batas performa absolut.',
                )}
              </p>
              <div className="mt-4">
                <LearningCurveChart />
              </div>
            </div>

            <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
              <h2 className="text-[16px] font-semibold text-[var(--text)]">
                {t('Complexity vs. Generalization Trade-off', 'Trade-off Kompleksitas vs. Generalisasi')}
              </h2>
              <p className="mt-1 text-[13px] leading-[1.6] text-[var(--text-muted)]">
                {t(
                  'Prior baseline regularization sweep illustrating how tree-depth and leaf-size constraints narrow the train–validation AP gap.',
                  'Sweep regularisasi baseline awal yang menunjukkan bagaimana batasan kedalaman pohon dan ukuran daun menekan kesenjangan AP latih–validasi.',
                )}
              </p>
              <div className="mt-4">
                <RegularizationSweepChart />
              </div>
            </div>
          </section>
        </div>
      )}

      {/* TAB 2: Calibration & Bands */}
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
                  {t('Selected Candidate Family', 'Keluarga Kandidat Terpilih')}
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
                {t('Prior Baseline Reference', 'Referensi Baseline Awal')}
              </p>
              <h2 className="mt-1 text-[16px] font-semibold text-[var(--text)]">
                {t(`Archived Uncalibrated Holdout (n = ${hist.n})`, `Arsip Holdout Tanpa Kalibrasi (n = ${hist.n})`)}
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
              <p className="mt-3 text-[12px] leading-[1.55] text-[var(--text-muted)]">
                {t(
                  'Reported separately from an earlier uncalibrated model protocol; not an independent evaluation of the final sigmoid-calibrated artifact.',
                  'Dilaporkan terpisah dari protokol model awal tanpa kalibrasi; bukan evaluasi independen atas artefak akhir terkalibrasi sigmoid.',
                )}
              </p>
            </div>
          </section>

          <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
              <h2 className="text-[16px] font-semibold text-[var(--text)]">
                {t('Probability Calibration Reliability Curves', 'Kurva Reliabilitas Kalibrasi Probabilitas')}
              </h2>
              <p className="mt-1 text-[13px] leading-[1.6] text-[var(--text-muted)]">
                {t(
                  'Comparing native, sigmoid, and isotonic calibration against the ideal diagonal (y = x). Ranking and probability accuracy are assessed separately without clinical calibration claims.',
                  'Membandingkan kalibrasi native, sigmoid, dan isotonik terhadap garis diagonal ideal (y = x). Pemeringkatan dan akurasi probabilitas dinilai terpisah tanpa klaim kalibrasi klinis.',
                )}
              </p>
              <div className="mt-4">
                <CalibrationReliabilityChart />
              </div>
            </div>

            <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
              <h2 className="text-[16px] font-semibold text-[var(--text)]">
                {t('Descriptive Probability Ranges (< 0.20, 0.20–0.35, >= 0.35)', 'Rentang Probabilitas Deskriptif (< 0,20, 0,20–0,35, >= 0,35)')}
              </h2>
              <p className="mt-1 text-[13px] leading-[1.6] text-[var(--text-muted)]">
                {t(
                  'Descriptive score ranges only—not clinical risk cutoffs. Positive survey labels still occur below 0.20.',
                  'Hanya rentang skor deskriptif—bukan ambang risiko klinis. Label survei positif tetap ditemukan di bawah 0,20.',
                )}
              </p>
              <div className="mt-4">
                <DescriptiveBandsChart />
              </div>
            </div>
          </section>
        </div>
      )}

      {/* TAB 3: Explainability & Audits */}
      {activeTab === 'explainability' && (
        <div className="mt-8 space-y-8">
          <section className="rounded-[12px] border border-[var(--warning)]/40 bg-[var(--warning-soft)] p-5">
            <div className="flex items-start gap-3">
              <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-[var(--warning)]" aria-hidden="true" />
              <div>
                <h2 className="text-[16px] font-semibold text-[var(--text)]">
                  {t(
                    'Principal Subgroup Failure Mode · In a Relationship',
                    'Mode Kegagalan Subgrup Utama · In a Relationship',
                  )}
                </h2>
                <p className="mt-1 text-[14px] leading-[1.65] text-[var(--text-secondary)]">
                  {t(
                    `Across n=${sub.rf_candidate_in_relationship_n} observations in the In a Relationship subgroup (${sub.positive_n} positive survey labels), Random Forest identified ${sub.sensitivity_numerator} positive observations at the fixed 0.50 threshold across all ${sub.repeat_count_same_result} repeats. In ${zeroPos.group} (n=${zeroPos.n}), ${zeroPos.positive_n} positive labels were recorded; zero recorded positives in this development subgroup never implies zero individual risk.`,
                    `Pada n=${sub.rf_candidate_in_relationship_n} observasi di subgrup In a Relationship (${sub.positive_n} label survei positif), Random Forest mengidentifikasi ${sub.sensitivity_numerator} observasi positif pada ambang tetap 0,50 di seluruh ${sub.repeat_count_same_result} pengulangan. Pada ${zeroPos.group} (n=${zeroPos.n}), tercatat ${zeroPos.positive_n} label positif; nol label positif pada subgrup pengembangan tidak pernah berarti risiko individu nol.`,
                  )}
                </p>
              </div>
            </div>
          </section>

          <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
              <h2 className="text-[16px] font-semibold text-[var(--text)]">
                {t('Held-Out Permutation Feature Importance', 'Kepentingan Fitur Permutasi Held-Out')}
              </h2>
              <p className="mt-1 text-[13px] leading-[1.6] text-[var(--text-muted)]">
                {t(
                  'Mean drop in held-out Average Precision when each predictor or feature group is permuted across outer validation folds (Regularized Random Forest).',
                  'Rata-rata penurunan Average Precision held-out saat setiap prediktor atau kelompok fitur dipermutasi pada fold validasi luar (Regularized Random Forest).',
                )}
              </p>
              <div className="mt-4">
                <PermutationImportanceChart />
              </div>
            </div>

            <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
              <h2 className="text-[16px] font-semibold text-[var(--text)]">
                {t('Additive Glass-Box Reference (EBM Main Effects)', 'Referensi Model Aditif Transparan (Efek Utama EBM)')}
              </h2>
              <p className="mt-1 text-[13px] leading-[1.6] text-[var(--text-muted)]">
                {t(
                  'Directional log-odds contributions from an Explainable Boosting Machine trained on the same development cohort for cross-model interpretability checks.',
                  'Kontribusi log-odds terarah dari Explainable Boosting Machine pada kohort pengembangan yang sama sebagai pembanding interpretabilitas lintas model.',
                )}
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

      {/* TAB 4: Governance & Scope */}
      {activeTab === 'limitations' && (
        <div className="mt-8 space-y-6">
          <section className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
            <h2 className="text-[18px] font-semibold text-[var(--text)]">
              {t('Separating Five Distinct Evaluation Dimensions', 'Memisahkan Lima Dimensi Evaluasi yang Berbeda')}
            </h2>
            <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3 text-[13.5px] leading-[1.6]">
              <div className="rounded-[8px] border border-[var(--border)] p-4">
                <h3 className="font-semibold text-[var(--text)]">{t('Aggregate Discrimination', 'Diskriminasi Agregat')}</h3>
                <p className="mt-1 text-[var(--text-secondary)]">
                  {t(
                    'ROC-AUC (0.744) and AP (0.503) quantify overall ranking across the development cohort, not individual diagnostic certainty.',
                    'ROC-AUC (0,744) dan AP (0,503) mengukur pemeringkatan keseluruhan pada kohort pengembangan, bukan kepastian diagnostik individu.',
                  )}
                </p>
              </div>
              <div className="rounded-[8px] border border-[var(--border)] p-4">
                <h3 className="font-semibold text-[var(--text)]">{t('Probability Calibration', 'Kalibrasi Probabilitas')}</h3>
                <p className="mt-1 text-[var(--text-secondary)]">
                  {t(
                    'Sigmoid calibration improved internal Brier score (0.1679) and log loss (0.5012), but external calibration remains untested.',
                    'Kalibrasi sigmoid memperbaiki Brier score internal (0,1679) dan log loss (0,5012), namun kalibrasi eksternal belum pernah diuji.',
                  )}
                </p>
              </div>
              <div className="rounded-[8px] border border-[var(--border)] p-4">
                <h3 className="font-semibold text-[var(--text)]">{t('Subgroup Reliability', 'Reliabilitas Subgrup')}</h3>
                <p className="mt-1 text-[var(--text-secondary)]">
                  {t(
                    'The In a Relationship subgroup recorded 0/134 positive detections at 0.50 across all 3 repeats—showing how aggregate metrics can mask subgroup blind spots.',
                    'Subgrup In a Relationship mencatat 0/134 deteksi positif pada ambang 0,50 di seluruh 3 pengulangan—menunjukkan metrik agregat dapat menutupi blind spot subgrup.',
                  )}
                </p>
              </div>
              <div className="rounded-[8px] border border-[var(--border)] p-4">
                <h3 className="font-semibold text-[var(--text)]">{t('Threshold-Dependent Performance', 'Performa Bergantung Ambang')}</h3>
                <p className="mt-1 text-[var(--text-secondary)]">
                  {t(
                    'The 0.20 and 0.35 boundaries are descriptive probability ranges only; positive survey outcomes still appear below 0.20.',
                    'Batas 0,20 dan 0,35 hanyalah rentang probabilitas deskriptif; luaran survei positif tetap muncul di bawah 0,20.',
                  )}
                </p>
              </div>
              <div className="rounded-[8px] border border-[var(--border)] p-4">
                <h3 className="font-semibold text-[var(--text)]">{t('Clinical Applicability', 'Keterterapan Klinis')}</h3>
                <p className="mt-1 text-[var(--text-secondary)]">
                  {t(
                    'External validation: not performed. The survey outcome is unverified clinically; prohibited for diagnosis, screening, or referrals.',
                    'Validasi eksternal: belum dilakukan. Luaran survei belum terverifikasi secara klinis; dilarang untuk diagnosis, skrining, atau rujukan.',
                  )}
                </p>
              </div>
            </div>
          </section>

          <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5 text-[13.5px] leading-[1.65]">
              <h2 className="text-[16px] font-semibold text-[var(--text)]">
                {t('External Validation & Intended Use', 'Validasi Eksternal & Batas Penggunaan')}
              </h2>
              <p className="mt-2.5 text-[var(--text-secondary)]">
                <strong className="text-[var(--text)]">{t('External validation:', 'Validasi eksternal:')}</strong>{' '}
                {t(
                  'Not performed; no documented independent compatible dataset is currently available.',
                  'Belum dilakukan; belum tersedia dataset independen kompatibel yang terdokumentasi.',
                )}
              </p>
              <p className="mt-2 text-[var(--text-secondary)]">
                <strong className="text-[var(--text)]">{t('Required before transport:', 'Syarat sebelum generalisasi eksternal:')}</strong>{' '}
                {t(
                  'Prospectively specified target population, verified label provenance, predictor timing, calibration, subgroup, and shift audits.',
                  'Spesifikasi prospektif populasi target, verifikasi definisi label, urutan waktu prediktor, serta audit kalibrasi, subgrup, dan pergeseran distribusi.',
                )}
              </p>
              <p className="mt-2 text-[var(--text-secondary)]">
                <strong className="text-[var(--text)]">{t('Allowed:', 'Diizinkan:')}</strong>{' '}
                {t(
                  'Educational research discussion of survey-label associations and model behavior.',
                  'Diskusi riset edukatif mengenai asosiasi label survei dan perilaku model.',
                )}
              </p>
              <p className="mt-2 text-[var(--text-secondary)]">
                <strong className="text-[var(--text)]">{t('Prohibited:', 'Dilarang:')}</strong>{' '}
                {t(
                  'Clinical diagnosis, individual screening, replacing professional assessment, operational decisions, future-incidence prediction, or causal claims.',
                  'Diagnosis klinis, skrining individu, pengganti asesmen profesional, keputusan operasional, prediksi insidensi masa depan, atau klaim kausal.',
                )}
              </p>
            </div>

            <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5 text-[13px]">
              <h2 className="text-[16px] font-semibold text-[var(--text)]">
                {t('Final Research Artifact Provenance', 'Provenans Artefak Riset Akhir')}
              </h2>
              <dl className="mt-3 space-y-2.5">
                <div className="flex justify-between gap-4">
                  <dt className="text-[var(--text-muted)]">{t('Model artifact', 'Artefak model')}</dt>
                  <dd className="font-mono-num text-[var(--text)]">models/research_pipeline.joblib</dd>
                </div>
                <div className="flex justify-between gap-4">
                  <dt className="text-[var(--text-muted)]">{t('Estimator & calibration', 'Estimator & kalibrasi')}</dt>
                  <dd className="font-mono-num text-[var(--text)]">
                    {humanizeFamilyName(finalModel.family)} · {finalModel.calibration}
                  </dd>
                </div>
                <div className="flex justify-between gap-4">
                  <dt className="text-[var(--text-muted)]">{t('Evaluated on historical holdout', 'Dievaluasi di holdout historis')}</dt>
                  <dd className="font-mono-num font-semibold text-[var(--text)]">
                    {finalModel.evaluated_on_historical_holdout ? t('Yes', 'Ya') : t('No (untouched)', 'Tidak (terpisah)')}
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
