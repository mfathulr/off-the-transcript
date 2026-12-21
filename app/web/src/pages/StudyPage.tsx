import { Link } from 'react-router-dom'
import { AlertTriangle, ArrowRight, FlaskConical } from 'lucide-react'
import { StatisticalAssociationChart } from '@/components/ResearchCharts'
import { useLanguage } from '@/context/LanguageContext'
import { observatory } from '@/lib/researchData'

export function StudyPage() {
  const { t } = useLanguage()
  const scope = observatory.research_scope
  const quality = observatory.data_quality
  const complete = observatory.repeated_nested_cv.complete_procedure.mean_across_repeats
  const sub = observatory.subgroup_limitations.relationship_dependency

  return (
    <div className="w-full px-4 md:px-6 lg:px-8">
      {/* 1. Research Overview */}
      <section className="grid grid-cols-1 gap-8 border-b border-[var(--border)] py-8 md:py-12 lg:grid-cols-[1.1fr_0.9fr] lg:items-start">
        <div className="max-w-[68ch]">
          <p className="text-[13px] font-semibold text-[var(--accent)]">
            {t(
              '1. Research Overview · Canonical Research Observatory',
              '1. Ringkasan Riset · Observatorium Riset Kanonis',
            )}
          </p>
          <h1 className="mt-3 text-[32px] font-bold leading-[1.14] text-[var(--text)] sm:text-[40px] lg:text-[44px]">
            {t(
              'Exploratory Machine Learning Study of Student Survey Mental Health',
              'Studi Machine Learning Eksploratif pada Survei Kesehatan Mental Mahasiswa',
            )}
          </h1>
          <p className="mt-4 text-[16px] leading-[1.7] text-[var(--text-secondary)]">
            {t(
              'This study investigates how demographic, social, living, and academic context variables relate to the recorded Depression=Yes survey outcome across ',
              'Studi ini menginvestigasi bagaimana variabel demografis, sosial, tempat tinggal, dan akademik berasosiasi dengan luaran survei Depression=Yes tercatat pada ',
            )}
            <span className="font-mono-num font-semibold text-[var(--text)]">
              {quality.source_rows.toLocaleString()}
            </span>{' '}
            {t(
              'university student survey records (3,571 development observations with 961 positive labels; 893 historical holdout records untouched in this final study).',
              'catatan survei mahasiswa (3.571 observasi pengembangan dengan 961 label positif; 893 data holdout historis tidak disentuh pada studi akhir ini).',
            )}
          </p>

          <div className="mt-6 flex flex-wrap items-center gap-3">
            <Link
              to="/observatory"
              className="inline-flex min-h-[44px] items-center gap-2 rounded-[8px] bg-[var(--brand-primary)] px-5 py-2.5 text-[14px] font-semibold text-[var(--on-primary)] no-underline hover:bg-[var(--brand-primary-hover)] transition-colors"
            >
              {t('Explore Model Observatory', 'Buka Observatorium Model')}
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
            <Link
              to="/lab"
              className="inline-flex min-h-[44px] items-center gap-2 rounded-[8px] border border-[var(--border-strong)] bg-[var(--surface)] px-5 py-2.5 text-[14px] font-medium text-[var(--text)] no-underline hover:bg-[var(--surface-hover)] transition-colors"
            >
              <FlaskConical className="h-4 w-4 text-[var(--accent)]" aria-hidden="true" />
              {t('View Synthetic Behavior Examples', 'Lihat Contoh Perilaku Sintetis')}
            </Link>
          </div>
        </div>

        {/* Primary Internal Repeated Nested CV Metrics */}
        <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5 md:p-6">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--border)] pb-3">
            <h2 className="text-[15px] font-semibold text-[var(--text)]">
              {t(
                'Complete-Procedure Internal Evaluation (3×5×3 Repeated Nested CV)',
                'Evaluasi Internal Prosedur Lengkap (3×5×3 Repeated Nested CV)',
              )}
            </h2>
            <span className="text-[12px] font-medium text-[var(--text-muted)]">
              n = {scope.development_n.toLocaleString()}
            </span>
          </div>

          <dl className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-3">
            <div>
              <dt className="text-[12px] text-[var(--text-muted)]">Average Precision</dt>
              <dd className="mt-1 font-mono-num text-[24px] font-bold text-[var(--text)]">
                {complete.average_precision.toFixed(3)}
              </dd>
            </div>
            <div>
              <dt className="text-[12px] text-[var(--text-muted)]">ROC-AUC</dt>
              <dd className="mt-1 font-mono-num text-[24px] font-bold text-[var(--text)]">
                {complete.roc_auc.toFixed(3)}
              </dd>
            </div>
            <div>
              <dt className="text-[12px] text-[var(--text-muted)]">Brier Score</dt>
              <dd className="mt-1 font-mono-num text-[24px] font-bold text-[var(--text)]">
                {complete.brier_score.toFixed(4)}
              </dd>
            </div>
            <div>
              <dt className="text-[12px] text-[var(--text-muted)]">Brier Skill Score</dt>
              <dd className="mt-1 font-mono-num text-[24px] font-bold text-[var(--text)]">
                {complete.brier_skill_score.toFixed(3)}
              </dd>
            </div>
            <div>
              <dt className="text-[12px] text-[var(--text-muted)]">Log Loss</dt>
              <dd className="mt-1 font-mono-num text-[24px] font-bold text-[var(--text)]">
                {complete.log_loss.toFixed(4)}
              </dd>
            </div>
            <div>
              <dt className="text-[12px] text-[var(--text-muted)]">
                {t('External validation', 'Validasi eksternal')}
              </dt>
              <dd className="mt-1 text-[13px] font-semibold text-[var(--warning)]">
                {t('Not performed', 'Belum dilakukan')}
              </dd>
            </div>
          </dl>

          <p className="mt-4 border-t border-[var(--border)] pt-3 text-[12.5px] leading-[1.6] text-[var(--text-muted)]">
            {t(
              'Primary figures reflect internal repeated nested CV of the complete family, hyperparameter, and calibration selection procedure. No independent external evaluation has been conducted on the final sigmoid-calibrated Random Forest artifact.',
              'Angka utama mencerminkan repeated nested CV internal untuk prosedur seleksi lengkap keluarga model, hiperparameter, dan kalibrasi. Belum ada evaluasi eksternal independen pada artefak akhir Random Forest terkalibrasi sigmoid.',
            )}
          </p>
        </div>
      </section>

      {/* Prominent Principal Subgroup Limitation */}
      <section className="mt-8 rounded-[12px] border border-[var(--warning)]/40 bg-[var(--warning-soft)] p-5">
        <div className="flex items-start gap-3">
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-[var(--warning)]" aria-hidden="true" />
          <div>
            <h2 className="text-[15px] font-semibold text-[var(--text)]">
              {t(
                'Principal Subgroup Failure Mode: In a Relationship (0/134 at 0.50)',
                'Keterbatasan Subgrup Utama: In a Relationship (0/134 pada ambang 0.50)',
              )}
            </h2>
            <p className="mt-1 text-[14px] leading-[1.65] text-[var(--text-secondary)]">
              {t(
                `Among ${sub.positive_n} observations with a positive survey label in the In a Relationship subgroup (n=${sub.rf_candidate_in_relationship_n}), Random Forest identified ${sub.sensitivity_numerator} at the fixed descriptive threshold of 0.50 in each of the ${sub.repeat_count_same_result} repeats. Aggregate discrimination (ROC-AUC 0.744) does not guarantee subgroup reliability.`,
                `Di antara ${sub.positive_n} observasi berlabel survei positif pada subgrup In a Relationship (n=${sub.rf_candidate_in_relationship_n}), Random Forest mendeteksi ${sub.sensitivity_numerator} kasus pada ambang deskriptif tetap 0.50 di setiap dari ${sub.repeat_count_same_result} pengulangan. Diskriminasi agregat (ROC-AUC 0.744) tidak menjamin reliabilitas subgrup.`,
              )}
            </p>
          </div>
        </div>
      </section>

      {/* 2. Data and Statistical Evidence */}
      <section className="py-10">
        <div className="max-w-[72ch]">
          <p className="text-[13px] font-semibold text-[var(--accent)]">
            {t('2. Data and Statistical Evidence', '2. Data dan Bukti Statistik')}
          </p>
          <h2 className="mt-1.5 text-[26px] font-bold text-[var(--text)]">
            {t(
              'Survey Scope, Leakage Control, and Descriptive Associations',
              'Cakupan Survei, Kontrol Kebocoran Data, dan Asosiasi Deskriptif',
            )}
          </h2>
          <p className="mt-2 text-[14.5px] leading-[1.65] text-[var(--text-secondary)]">
            {t(
              `Development data comprises ${quality.development_rows.toLocaleString()} records with 0 missing values and 0 exact duplicates. Of ${quality.coarse_profile_overlap.repeated_profiles} repeated coarse socio-demographic profiles, ${quality.coarse_profile_overlap.mixed_label_profiles} contain both Yes and No outcomes. Excluded predictors: ${scope.excluded_predictors.join(', ')} (target leakage / geographic confounding).`,
              `Data pengembangan mencakup ${quality.development_rows.toLocaleString()} catatan dengan 0 nilai hilang dan 0 duplikat persis. Dari ${quality.coarse_profile_overlap.repeated_profiles} profil sosio-demografis kasar yang berulang, ${quality.coarse_profile_overlap.mixed_label_profiles} memiliki label Yes dan No sekaligus. Prediktor dikecualikan: ${scope.excluded_predictors.join(', ')} (kebocoran target / perancu geografis).`,
            )}
          </p>
        </div>

        <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
          <StatisticalAssociationChart
            title={t('Gender × Relationship Status (n=3,571 scope)', 'Jenis Kelamin × Status Hubungan (cakupan n=3.571)')}
            subtitle={t(
              'Observed Depression=Yes rates with 95% Wilson CIs (small/zero-positive cells suppressed).',
              'Tingkat Depression=Yes tercatat beserta 95% Wilson CI (sel kecil/nol-positif disupresi).',
            )}
            rows={observatory.statistical_eda.relationship_gender_counts}
          />
          <StatisticalAssociationChart
            title={t('CGPA × Friend Circle (n=3,571 scope)', 'IPK × Lingkar Pertemanan (cakupan n=3.571)')}
            subtitle={t(
              'Observed Depression=Yes rates across academic and social-support strata.',
              'Tingkat Depression=Yes tercatat pada strata akademik dan dukungan sosial.',
            )}
            rows={observatory.statistical_eda.cgpa_friend_counts}
          />
        </div>

        {/* Holm-Bonferroni Interaction LRTs */}
        <div className="mt-6 rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
          <h3 className="text-[15px] font-semibold text-[var(--text)]">
            {t(
              'Multivariate Interaction Likelihood-Ratio Tests (Holm-Bonferroni Adjusted)',
              'Uji Rasio Kemungkinan Interaksi Multivariat (Penyesuaian Holm-Bonferroni)',
            )}
          </h3>
          <p className="mt-1 text-[13px] text-[var(--text-muted)]">
            {observatory.statistical_eda.caution}
          </p>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-[13px]">
              <thead>
                <tr className="border-b border-[var(--border)] text-[var(--text-muted)]">
                  <th className="py-2 pr-4 font-medium">{t('Interaction pair', 'Pasangan interaksi')}</th>
                  <th className="py-2 pr-4 font-medium">LRT</th>
                  <th className="py-2 font-medium">{t('Holm-adjusted p', 'p-value Holm')}</th>
                </tr>
              </thead>
              <tbody>
                {observatory.statistical_eda.interaction_tests.map((item) => (
                  <tr key={item.pair} className="border-b border-[var(--border)]/60">
                    <td className="py-2 pr-4 font-medium text-[var(--text)]">{item.pair}</td>
                    <td className="py-2 pr-4 font-mono-num text-[var(--text-secondary)]">
                      {item.likelihood_ratio.toFixed(2)}
                    </td>
                    <td className="py-2 font-mono-num text-[var(--text-secondary)]">
                      {item.holm_p < 0.001 ? '< 0.001' : item.holm_p.toFixed(4)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>
    </div>
  )
}
