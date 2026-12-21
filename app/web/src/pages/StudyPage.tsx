import { Link } from 'react-router-dom'
import { AlertTriangle, ArrowRight, FlaskConical } from 'lucide-react'
import { CollapsibleSection } from '@/components/CollapsibleSection'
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
      {/* Executive Hero & Performance Summary */}
      <section className="grid grid-cols-1 gap-8 border-b border-[var(--border)] py-8 md:py-12 lg:grid-cols-[1.08fr_0.92fr] lg:items-start">
        <div className="max-w-[66ch]">
          <p className="text-[13px] font-semibold text-[var(--accent)]">
            {t(
              'Data Science Research Showcase · Student Mental Health',
              'Showcase Riset Sains Data · Kesehatan Mental Mahasiswa',
            )}
          </p>
          <h1 className="mt-3 text-[32px] font-bold leading-[1.14] tracking-[-0.02em] text-[var(--text)] sm:text-[40px] lg:text-[44px]">
            {t(
              'Beyond grades: how social and academic context shapes student depression risk.',
              'Melampaui nilai akademik: peran konteks sosial dan akademik pada risiko depresi mahasiswa.',
            )}
          </h1>
          <p className="mt-4 text-[15.5px] leading-[1.7] text-[var(--text-secondary)]">
            {t(
              'An observational machine learning study examining how peer support, relationship context, living conditions, and academic standing relate to recorded depression outcomes across ',
              'Studi machine learning observasional yang mengkaji keterkaitan dukungan pertemanan, status hubungan, kondisi tempat tinggal, dan performa akademik terhadap luaran depresi tercatat pada ',
            )}
            <span className="font-mono-num font-semibold text-[var(--text)]">
              {quality.source_rows.toLocaleString()}
            </span>{' '}
            {t(
              'university survey responses. Built to communicate real-world modeling trade-offs and subgroup blind spots transparently—not as a clinical diagnostic tool.',
              'responden survei mahasiswa. Dirancang untuk memaparkan kekuatan model sekaligus titik lemah subgrup secara transparan—bukan sebagai alat diagnosis klinis.',
            )}
          </p>

          <div className="mt-7 flex flex-wrap items-center gap-3">
            <Link
              to="/model"
              className="inline-flex min-h-[44px] items-center gap-2 rounded-[8px] bg-[var(--brand-primary)] px-5 py-2.5 text-[14px] font-semibold text-[var(--on-primary)] no-underline hover:bg-[var(--brand-primary-hover)] transition-colors"
            >
              {t('Explore Model Insights', 'Lihat Analisis Model')}
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
            <Link
              to="/behavior"
              className="inline-flex min-h-[44px] items-center gap-2 rounded-[8px] border border-[var(--border-strong)] bg-[var(--surface)] px-5 py-2.5 text-[14px] font-medium text-[var(--text)] no-underline hover:bg-[var(--surface-hover)] transition-colors"
            >
              <FlaskConical className="h-4 w-4 text-[var(--accent)]" aria-hidden="true" />
              {t('Open Behavior Explorer', 'Buka Eksplorasi Model')}
            </Link>
          </div>
        </div>

        {/* Executive Performance Card */}
        <div
          className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5 md:p-6"
          style={{ boxShadow: 'var(--shadow-sm)' }}
        >
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--border)] pb-3">
            <h2 className="text-[15px] font-semibold text-[var(--text)]">
              {t(
                'Model Performance Summary (Internal Validation)',
                'Ringkasan Performa Model (Validasi Internal)',
              )}
            </h2>
            <span className="rounded-full bg-[var(--surface-subtle)] px-2.5 py-0.5 font-mono-num text-[12px] font-medium text-[var(--text-secondary)]">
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
              <dt className="text-[12px] text-[var(--text-muted)]">Brier Skill</dt>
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
              <dd className="mt-1.5 inline-flex rounded-full bg-[var(--warning-soft)] px-2.5 py-0.5 text-[12px] font-semibold text-[var(--warning)]">
                {t('Not performed', 'Belum dilakukan')}
              </dd>
            </div>
          </dl>

          <p className="mt-4 border-t border-[var(--border)] pt-3 text-[12.5px] leading-[1.6] text-[var(--text-muted)]">
            {t(
              'Measured via internal 3×5×3 repeated nested cross-validation (961 positive survey labels; 893 historical holdout records kept untouched). Independent external validation has not been performed.',
              'Diukur melalui validasi silang internal berlapis 3×5×3 (961 label survei positif; 893 data holdout historis dijaga tetap terpisah). Validasi eksternal independen belum dilakukan.',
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
                'Critical Subgroup Blind Spot · In a Relationship (0/134 detected at 0.50)',
                'Titik Lemah Subgrup Utama · In a Relationship (0/134 terdeteksi pada ambang 0,50)',
              )}
            </h2>
            <p className="mt-1 text-[14px] leading-[1.65] text-[var(--text-secondary)]">
              {t(
                `Among ${sub.positive_n} students with a positive survey label in the In a Relationship subgroup (n=${sub.rf_candidate_in_relationship_n}), Random Forest flagged ${sub.sensitivity_numerator} at a fixed 0.50 cutoff in every validation repeat. Strong overall ranking (ROC-AUC 0.744) does not guarantee reliable detection across every student group.`,
                `Di antara ${sub.positive_n} mahasiswa berlabel survei positif pada subgrup In a Relationship (n=${sub.rf_candidate_in_relationship_n}), Random Forest mendeteksi ${sub.sensitivity_numerator} kasus pada ambang tetap 0,50 di setiap pengulangan validasi. Pemeringkatan agregat yang baik (ROC-AUC 0,744) tidak menjamin keandalan deteksi di setiap kelompok mahasiswa.`,
              )}
            </p>
          </div>
        </div>
      </section>

      {/* Empirical Data & Key Patterns */}
      <section className="py-10">
        <div className="max-w-[72ch]">
          <p className="text-[13px] font-semibold text-[var(--accent)]">
            {t('Key Empirical Patterns', 'Temuan Empiris Utama')}
          </p>
          <h2 className="mt-1.5 text-[26px] font-bold tracking-[-0.01em] text-[var(--text)]">
            {t(
              'What the Survey Data Reveals Before Modeling',
              'Pola Utama dalam Data Survei Sebelum Pemodelan',
            )}
          </h2>
          <p className="mt-2.5 text-[14.5px] leading-[1.65] text-[var(--text-secondary)]">
            {t(
              `Across ${quality.development_rows.toLocaleString()} complete survey profiles, social context shows the strongest association with recorded depression—yet ${quality.coarse_profile_overlap.mixed_label_profiles} of ${quality.coarse_profile_overlap.repeated_profiles} identical socio-demographic profiles still contain both positive and negative outcomes. Two fields (${scope.excluded_predictors.join(', ')}) were removed upfront to eliminate target leakage and geographic confounding.`,
              `Pada ${quality.development_rows.toLocaleString()} profil survei lengkap, konteks sosial menunjukkan asosiasi terkuat dengan depresi tercatat—namun ${quality.coarse_profile_overlap.mixed_label_profiles} dari ${quality.coarse_profile_overlap.repeated_profiles} profil sosio-demografis yang identik tetap memiliki label positif dan negatif sekaligus. Dua variabel (${scope.excluded_predictors.join(', ')}) dikeluarkan sejak awal untuk mencegah kebocoran target dan perancu geografis.`,
            )}
          </p>
        </div>

        <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
          <StatisticalAssociationChart
            title={t('Gender × Relationship Status (n = 3,571)', 'Jenis Kelamin × Status Hubungan (n = 3.571)')}
            subtitle={t(
              'Recorded positive rates with 95% Wilson confidence intervals (small cells suppressed).',
              'Prevalensi tercatat beserta interval kepercayaan Wilson 95% (sel kecil disupresi).',
            )}
            rows={observatory.statistical_eda.relationship_gender_counts}
          />
          <StatisticalAssociationChart
            title={t('CGPA × Friend Circle (n = 3,571)', 'IPK × Lingkar Pertemanan (n = 3.571)')}
            subtitle={t(
              'Recorded positive rates across academic standing and peer-support strata.',
              'Prevalensi tercatat pada strata performa akademik dan dukungan pertemanan.',
            )}
            rows={observatory.statistical_eda.cgpa_friend_counts}
          />
        </div>

        <div className="mt-6">
          <CollapsibleSection
            id="statistical-interaction-tests"
            title={t('Statistical Interaction Tests (Technical Reference)', 'Uji Interaksi Statistik (Referensi Teknis)')}
            summary={t(
              'Holm-Bonferroni adjusted likelihood-ratio tests for pairwise feature interactions.',
              'Uji rasio kemungkinan (LRT) dengan penyesuaian Holm-Bonferroni untuk interaksi antar fitur.',
            )}
            defaultOpen={false}
          >
            <p className="text-[13px] text-[var(--text-muted)]">
              {t(
                'Cross-sectional associations only. Quasi-complete separation in Gender × Relationship Status makes individual regression coefficients unstable.',
                'Hanya asosiasi potong-lintang (non-kausal). Pemisahan kuasi-sempurna pada Jenis Kelamin × Status Hubungan membuat koefisien regresi individual tidak stabil.',
              )}
            </p>
            <div className="mt-4 overflow-x-auto">
              <table className="w-full text-left text-[13px]">
                <thead>
                  <tr className="border-b border-[var(--border)] text-[var(--text-muted)]">
                    <th className="py-2 pr-4 font-medium">{t('Interaction pair', 'Pasangan interaksi')}</th>
                    <th className="py-2 pr-4 font-medium">{t('LR statistic', 'Statistik LR')}</th>
                    <th className="py-2 font-medium">{t('Holm-adjusted p', 'p-value Holm')}</th>
                  </tr>
                </thead>
                <tbody>
                  {observatory.statistical_eda.interaction_tests.map((item) => (
                    <tr
                      key={item.pair}
                      className="border-b border-[var(--border)]/60 transition-colors hover:bg-[var(--surface-hover)]/50"
                    >
                      <td className="py-2.5 pr-4 font-medium text-[var(--text)]">{item.pair}</td>
                      <td className="py-2.5 pr-4 font-mono-num text-[var(--text-secondary)]">
                        {item.likelihood_ratio.toFixed(2)}
                      </td>
                      <td className="py-2.5 font-mono-num text-[var(--text-secondary)]">
                        {item.holm_p < 0.001 ? '< 0.001' : item.holm_p.toFixed(4)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CollapsibleSection>
        </div>
      </section>
    </div>
  )
}
