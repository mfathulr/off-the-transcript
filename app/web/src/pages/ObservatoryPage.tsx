import { useSearchParams } from 'react-router-dom'
import { AlertTriangle } from 'lucide-react'
import { CollapsibleSection } from '@/components/CollapsibleSection'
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

type ModelTab = 'comparison' | 'calibration' | 'drivers' | 'governance'

export function ObservatoryPage() {
  const { t } = useLanguage()
  const [searchParams, setSearchParams] = useSearchParams()
  const rawTab = searchParams.get('tab') as string | null
  const normalizedTab: ModelTab =
    rawTab === 'calibration' || rawTab === 'evaluation'
      ? 'calibration'
      : rawTab === 'drivers' || rawTab === 'explainability'
        ? 'drivers'
        : rawTab === 'governance' || rawTab === 'limitations' || rawTab === 'responsible-ai'
          ? 'governance'
          : 'comparison'

  const setTab = (tab: ModelTab) => setSearchParams({ tab }, { replace: true })

  const complete = observatory.repeated_nested_cv.complete_procedure
  const rfCand = observatory.repeated_nested_cv.candidates.find((c) => c.family === 'rf_regularized')
  const hist = observatory.historical_v1_holdout
  const sub = observatory.subgroup_limitations.relationship_dependency
  const zeroPos = observatory.subgroup_limitations.zero_positive_intersection
  const finalModel = observatory.final_research_model

  const tabs: Array<{ key: ModelTab; label: string }> = [
    { key: 'comparison', label: t('Model Comparison', 'Perbandingan Model') },
    { key: 'calibration', label: t('Calibration & Score Bands', 'Kalibrasi & Rentang Skor') },
    { key: 'drivers', label: t('Feature Drivers & Blind Spots', 'Faktor Penggerak & Titik Lemah') },
    { key: 'governance', label: t('Governance & Limitations', 'Tata Kelola & Batasan') },
  ]

  return (
    <div className="w-full px-4 py-8 md:px-6 md:py-10 lg:px-8">
      <div className="max-w-[74ch]">
        <p className="text-[13px] font-semibold text-[var(--accent)]">
          {t('Model Insights · Selection, Calibration & Reliability', 'Analisis Model · Seleksi, Kalibrasi & Reliabilitas')}
        </p>
        <h1 className="mt-2 text-[30px] font-bold leading-[1.2] tracking-[-0.02em] text-[var(--text)] md:text-[36px]">
          {t('How the Model Performs—and Where It Falls Short', 'Performa Model—dan di Mana Batasannya')}
        </h1>
        <p className="mt-3 text-[15px] leading-[1.7] text-[var(--text-secondary)]">
          {t(
            'A transparent look at why regularized Random Forest was selected over five alternatives, how probability calibration behaves, which student features drive predictions, and which safeguards govern interpretation.',
            'Tinjauan transparan mengapa Regularized Random Forest dipilih dibanding lima alternatif lain, bagaimana perilaku kalibrasi probabilitasnya, fitur apa yang paling memengaruhi skor, serta batasan interpretasinya.',
          )}
        </p>
      </div>

      {/* Tabs */}
      <div
        role="tablist"
        aria-label={t('Model insights sections', 'Bagian analisis model')}
        className="mt-6 flex flex-wrap gap-2 border-b border-[var(--border)] pb-3"
      >
        {tabs.map((tab) => {
          const active = normalizedTab === tab.key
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

      {/* TAB 1: Model Comparison */}
      {normalizedTab === 'comparison' && (
        <div className="mt-8 space-y-6">
          <section className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
            <h2 className="text-[18px] font-semibold text-[var(--text)]">
              {t('Model Ranking Across Candidate Families', 'Perbandingan Performa Antar Keluarga Model')}
            </h2>
            <p className="mt-1 text-[13.5px] leading-[1.6] text-[var(--text-secondary)]">
              {t(
                'Regularized Random Forest achieved the strongest Average Precision (0.509) and lowest Brier score (0.1673) across internal validation (n = 3,571; 3×5×3 repeated nested CV).',
                'Regularized Random Forest mencapai Average Precision terbaik (0,509) dan Brier score terendah (0,1673) pada validasi internal (n = 3.571; validasi silang berlapis 3×5×3).',
              )}
            </p>
            <div className="mt-4">
              <ModelDiscriminationChart />
            </div>
          </section>

          <section className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
            <h2 className="text-[18px] font-semibold text-[var(--text)]">
              {t('Which Feature Groups Matter Most', 'Kelompok Fitur yang Paling Berpengaruh')}
            </h2>
            <p className="mt-1 text-[13.5px] leading-[1.6] text-[var(--text-secondary)]">
              {t(
                'Removing social-context features (relationship status and friend circle) causes the sharpest drop in Average Precision across every tested model family.',
                'Menghapus fitur konteks sosial (status hubungan dan lingkar pertemanan) menimbulkan penurunan Average Precision paling tajam di seluruh keluarga model.',
              )}
            </p>
            <div className="mt-4">
              <FeatureAblationChart />
            </div>
          </section>

          <CollapsibleSection
            id="generalization-diagnostics"
            title={t('Learning Curve & Regularization Diagnostics (Technical Details)', 'Kurva Pembelajaran & Diagnostik Regularisasi (Detail Teknis)')}
            summary={t(
              'Sample-size scaling and tree-depth complexity trade-offs used to control overfitting.',
              'Skala ukuran sampel dan kontrol kompleksitas pohon untuk menekan overfitting.',
            )}
            defaultOpen={false}
          >
            <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
              <div>
                <h3 className="text-[15px] font-semibold text-[var(--text)]">
                  {t('Sample-Size Learning Curve', 'Kurva Pembelajaran Ukuran Sampel')}
                </h3>
                <p className="mt-1 text-[12.5px] text-[var(--text-muted)]">
                  {t(
                    'Validation AP stabilizes as training size increases on a single training-side split.',
                    'AP validasi stabil seiring bertambahnya ukuran sampel latih pada satu pembagian data.',
                  )}
                </p>
                <div className="mt-3">
                  <LearningCurveChart />
                </div>
              </div>
              <div>
                <h3 className="text-[15px] font-semibold text-[var(--text)]">
                  {t('Complexity vs. Generalization Trade-off', 'Trade-off Kompleksitas vs. Generalisasi')}
                </h3>
                <p className="mt-1 text-[12.5px] text-[var(--text-muted)]">
                  {t(
                    'Prior baseline sweep illustrating how depth and leaf constraints narrow the train–validation AP gap.',
                    'Sweep baseline awal yang menunjukkan bagaimana batasan kedalaman dan daun menekan kesenjangan AP latih–validasi.',
                  )}
                </p>
                <div className="mt-3">
                  <RegularizationSweepChart />
                </div>
              </div>
            </div>
          </CollapsibleSection>
        </div>
      )}

      {/* TAB 2: Calibration & Score Bands */}
      {normalizedTab === 'calibration' && (
        <div className="mt-8 space-y-8">
          <section className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            <div className="rounded-[12px] border border-[var(--accent)]/50 bg-[var(--surface)] p-5">
              <p className="text-[12px] font-semibold uppercase tracking-wide text-[var(--accent)]">
                {t('Primary Internal Evaluation', 'Evaluasi Internal Utama')}
              </p>
              <h2 className="mt-1 text-[16px] font-semibold text-[var(--text)]">
                {t('Complete Selection Procedure', 'Keseluruhan Prosedur Seleksi')}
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
                  <dt className="text-[var(--text-muted)]">Brier Skill</dt>
                  <dd className="font-mono-num font-bold">{complete.mean_across_repeats.brier_skill_score.toFixed(3)}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-[var(--text-muted)]">Log Loss</dt>
                  <dd className="font-mono-num font-bold">{complete.mean_across_repeats.log_loss.toFixed(4)}</dd>
                </div>
              </dl>
              <p className="mt-3 text-[12px] text-[var(--text-muted)]">
                {t('Internal 3×5×3 repeated nested CV (n = 3,571).', 'Validasi silang berlapis internal 3×5×3 (n = 3.571).')}
              </p>
            </div>

            {rfCand && (
              <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
                <p className="text-[12px] font-semibold uppercase tracking-wide text-[var(--text-muted)]">
                  {t('Selected Model Family', 'Keluarga Model Terpilih')}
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
                    <dt className="text-[var(--text-muted)]">Brier Skill</dt>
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
                {t(`Archived Holdout (n = ${hist.n})`, `Arsip Holdout (n = ${hist.n})`)}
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
                  'From an earlier uncalibrated model protocol; not an independent evaluation of the final calibrated model.',
                  'Dari protokol model awal tanpa kalibrasi; bukan evaluasi independen atas model akhir terkalibrasi.',
                )}
              </p>
            </div>
          </section>

          <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
              <h2 className="text-[16px] font-semibold text-[var(--text)]">
                {t('Probability Calibration Curves', 'Kurva Kalibrasi Probabilitas')}
              </h2>
              <p className="mt-1 text-[13px] leading-[1.6] text-[var(--text-muted)]">
                {t(
                  'Sigmoid calibration aligns predicted probabilities closer to observed rates (ideal line y = x), without making clinical calibration claims.',
                  'Kalibrasi sigmoid menyelaraskan probabilitas model lebih dekat dengan prevalensi aktual (garis ideal y = x), tanpa klaim kalibrasi klinis.',
                )}
              </p>
              <div className="mt-4">
                <CalibrationReliabilityChart />
              </div>
            </div>

            <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
              <h2 className="text-[16px] font-semibold text-[var(--text)]">
                {t('Descriptive Score Ranges (< 0.20, 0.20–0.35, >= 0.35)', 'Rentang Skor Deskriptif (< 0,20, 0,20–0,35, >= 0,35)')}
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

      {/* TAB 3: Feature Drivers & Blind Spots */}
      {normalizedTab === 'drivers' && (
        <div className="mt-8 space-y-6">
          <section className="rounded-[12px] border border-[var(--warning)]/40 bg-[var(--warning-soft)] p-5">
            <div className="flex items-start gap-3">
              <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-[var(--warning)]" aria-hidden="true" />
              <div>
                <h2 className="text-[16px] font-semibold text-[var(--text)]">
                  {t(
                    'Principal Subgroup Blind Spot · In a Relationship',
                    'Titik Lemah Subgrup Utama · In a Relationship',
                  )}
                </h2>
                <p className="mt-1 text-[14px] leading-[1.65] text-[var(--text-secondary)]">
                  {t(
                    `Across n=${sub.rf_candidate_in_relationship_n} students in the In a Relationship subgroup (${sub.positive_n} positive survey labels), Random Forest flagged ${sub.sensitivity_numerator} positive cases at a fixed 0.50 threshold in every repeat. In ${zeroPos.group} (n=${zeroPos.n}), ${zeroPos.positive_n} positive labels were recorded; zero recorded positives never implies zero individual risk.`,
                    `Pada n=${sub.rf_candidate_in_relationship_n} mahasiswa di subgrup In a Relationship (${sub.positive_n} label survei positif), Random Forest mendeteksi ${sub.sensitivity_numerator} kasus positif pada ambang tetap 0,50 di setiap pengulangan. Pada ${zeroPos.group} (n=${zeroPos.n}), tercatat ${zeroPos.positive_n} label positif; nol label tercatat tidak pernah berarti risiko individu nol.`,
                  )}
                </p>
              </div>
            </div>
          </section>

          <section className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
            <h2 className="text-[16px] font-semibold text-[var(--text)]">
              {t('What Drives Model Predictions (Permutation Importance)', 'Faktor Penggerak Skor Model (Permutation Importance)')}
            </h2>
            <p className="mt-1 text-[13px] leading-[1.6] text-[var(--text-muted)]">
              {t(
                'Average drop in held-out Average Precision when each predictor or feature group is shuffled across validation folds.',
                'Rata-rata penurunan Average Precision saat setiap prediktor atau kelompok fitur diacak pada fold validasi.',
              )}
            </p>
            <div className="mt-4">
              <PermutationImportanceChart />
            </div>
          </section>

          <CollapsibleSection
            id="additive-ebm-reference"
            title={t('Additive Glass-Box Reference (EBM Main Effects)', 'Referensi Model Aditif Transparan (Efek Utama EBM)')}
            summary={t(
              'Directional log-odds contributions from an Explainable Boosting Machine trained on the same cohort.',
              'Kontribusi log-odds terarah dari Explainable Boosting Machine pada kohort yang sama.',
            )}
            defaultOpen={false}
          >
            <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
              {observatory.explainability.ebm_reference.representative_functions.slice(0, 6).map((fn) => (
                <div
                  key={fn.term}
                  className="rounded-[8px] border border-[var(--border)] bg-[var(--surface-subtle)] p-3"
                >
                  <div className="flex items-center justify-between text-[13px]">
                    <span className="font-semibold text-[var(--text)]">{humanizeFeatureName(fn.term)}</span>
                    <span className="font-mono-num text-[11.5px] text-[var(--text-muted)]">
                      {t('Centered log-odds', 'Efek log-odds terpusat')}
                    </span>
                  </div>
                  <div className="mt-2 flex flex-wrap gap-2 text-[12px]">
                    {fn.representative_points.slice(0, 5).map((pt) => (
                      <span
                        key={pt.level_or_interval}
                        className="rounded border border-[var(--border)] bg-[var(--surface)] px-2 py-0.5 font-mono-num text-[var(--text-secondary)]"
                      >
                        {pt.level_or_interval}: {pt.centered_log_odds_effect >= 0 ? '+' : ''}
                        {pt.centered_log_odds_effect.toFixed(2)}
                      </span>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </CollapsibleSection>
        </div>
      )}

      {/* TAB 4: Governance & Limitations */}
      {normalizedTab === 'governance' && (
        <div className="mt-8 space-y-6">
          <section className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
            <h2 className="text-[18px] font-semibold text-[var(--text)]">
              {t('Five Key Principles for Interpreting These Results', 'Lima Prinsip Utama Membaca Hasil Studi Ini')}
            </h2>
            <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3 text-[13.5px] leading-[1.6]">
              <div className="rounded-[8px] border border-[var(--border)] p-4">
                <h3 className="font-semibold text-[var(--text)]">{t('Aggregate Discrimination', 'Diskriminasi Agregat')}</h3>
                <p className="mt-1 text-[var(--text-secondary)]">
                  {t(
                    'ROC-AUC (0.744) and AP (0.503) measure group-level ranking, not individual diagnostic certainty.',
                    'ROC-AUC (0,744) dan AP (0,503) mengukur pemeringkatan tingkat kelompok, bukan kepastian diagnostik individu.',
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
                    'In a Relationship recorded 0/134 detections at 0.50 across all 3 repeats—aggregate metrics can mask subgroup blind spots.',
                    'Subgrup In a Relationship mencatat 0/134 deteksi pada ambang 0,50 di seluruh 3 pengulangan—metrik agregat dapat menutupi titik lemah subgrup.',
                  )}
                </p>
              </div>
              <div className="rounded-[8px] border border-[var(--border)] p-4">
                <h3 className="font-semibold text-[var(--text)]">{t('Threshold Dependence', 'Ketergantungan Ambang')}</h3>
                <p className="mt-1 text-[var(--text-secondary)]">
                  {t(
                    'The 0.20 and 0.35 boundaries are descriptive ranges only; positive survey outcomes still appear below 0.20.',
                    'Batas 0,20 dan 0,35 hanyalah rentang deskriptif; luaran survei positif tetap muncul di bawah 0,20.',
                  )}
                </p>
              </div>
              <div className="rounded-[8px] border border-[var(--border)] p-4">
                <h3 className="font-semibold text-[var(--text)]">{t('Clinical Boundaries', 'Batasan Klinis')}</h3>
                <p className="mt-1 text-[var(--text-secondary)]">
                  {t(
                    'External validation: not performed. Prohibited for clinical diagnosis, personal screening, or referral decisions.',
                    'Validasi eksternal: belum dilakukan. Dilarang untuk diagnosis klinis, skrining personal, atau keputusan rujukan.',
                  )}
                </p>
              </div>
            </div>
          </section>

          <section className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5 text-[13.5px] leading-[1.65]">
            <h2 className="text-[16px] font-semibold text-[var(--text)]">
              {t('Intended Use & External Validation Status', 'Batas Penggunaan & Status Validasi Eksternal')}
            </h2>
            <p className="mt-2.5 text-[var(--text-secondary)]">
              <strong className="text-[var(--text)]">{t('External validation:', 'Validasi eksternal:')}</strong>{' '}
              {t(
                'Not performed; no documented independent compatible dataset is currently available.',
                'Belum dilakukan; belum tersedia dataset independen kompatibel yang terdokumentasi.',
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
          </section>

          <CollapsibleSection
            id="artifact-provenance"
            title={t('Artifact Provenance & Checksums (Technical Verification)', 'Provenans Artefak & Checksum (Verifikasi Teknis)')}
            summary={t(
              'Cryptographic hashes linking the published observatory export and final model artifact.',
              'Hash kriptografis yang menghubungkan export publik dan artefak model akhir.',
            )}
            defaultOpen={false}
          >
            <dl className="space-y-2.5 text-[13px]">
              <div className="flex flex-wrap justify-between gap-4">
                <dt className="text-[var(--text-muted)]">{t('Model artifact', 'Artefak model')}</dt>
                <dd className="font-mono-num text-[var(--text)]">models/research_pipeline.joblib</dd>
              </div>
              <div className="flex flex-wrap justify-between gap-4">
                <dt className="text-[var(--text-muted)]">{t('Estimator & calibration', 'Estimator & kalibrasi')}</dt>
                <dd className="font-mono-num text-[var(--text)]">
                  {humanizeFamilyName(finalModel.family)} · {finalModel.calibration}
                </dd>
              </div>
              <div className="flex flex-wrap justify-between gap-4">
                <dt className="text-[var(--text-muted)]">{t('Evaluated on historical holdout', 'Dievaluasi di holdout historis')}</dt>
                <dd className="font-mono-num font-semibold text-[var(--text)]">
                  {finalModel.evaluated_on_historical_holdout ? t('Yes', 'Ya') : t('No (untouched)', 'Tidak (terpisah)')}
                </dd>
              </div>
              <div className="flex flex-wrap justify-between gap-4">
                <dt className="text-[var(--text-muted)]">Model SHA-256</dt>
                <dd className="font-mono-num text-[11.5px] text-[var(--text-secondary)] break-all">
                  {finalModel.model_artifact_sha256}
                </dd>
              </div>
              <div className="flex flex-wrap justify-between gap-4">
                <dt className="text-[var(--text-muted)]">Export SHA-256</dt>
                <dd className="font-mono-num text-[11.5px] text-[var(--text-secondary)] break-all">
                  {researchManifest.export_sha256}
                </dd>
              </div>
            </dl>
          </CollapsibleSection>
        </div>
      )}
    </div>
  )
}
