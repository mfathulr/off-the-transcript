import { ClusteringDiagnosticsChart } from '@/components/ResearchCharts'
import { useLanguage } from '@/context/LanguageContext'
import { humanizeFeatureName, observatory } from '@/lib/researchData'

export function ExplorerPage() {
  const { t } = useLanguage()
  const clustering = observatory.clustering_context

  return (
    <div className="w-full px-4 py-8 md:px-6 md:py-10 lg:px-8">
      <div className="max-w-[74ch]">
        <p className="text-[13px] font-semibold text-[var(--accent)]">
          {t('Cohorts & Audits · Student Segments & Reliability', 'Kohort & Audit · Segmen Mahasiswa & Reliabilitas')}
        </p>
        <h1 className="mt-2 text-[30px] font-bold leading-[1.2] tracking-[-0.02em] text-[var(--text)] md:text-[36px]">
          {t('Student Context Segments & Subgroup Audits', 'Segmen Konteks Mahasiswa & Audit Subgrup')}
        </h1>
        <p className="mt-3 text-[15px] leading-[1.7] text-[var(--text-secondary)]">
          {t(
            'Exploring how student profiles group naturally by social and academic context, alongside aggregate subgroup reliability metrics across every major demographic stratum.',
            'Menelusuri bagaimana profil mahasiswa mengelompok secara alami berdasarkan konteks sosial dan akademik, berdampingan dengan metrik reliabilitas subgrup di setiap strata demografis utama.',
          )}
        </p>
      </div>

      {/* Contextual Clustering */}
      <section className="mt-8 grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
          <h2 className="text-[16px] font-semibold text-[var(--text)]">
            {t('Context Segmentation Diagnostics (k = 2 to 6)', 'Diagnostik Segmentasi Konteks (k = 2 hingga 6)')}
          </h2>
          <p className="mt-1 text-[13px] leading-[1.6] text-[var(--text-muted)]">
            {t(
              'Subsample Adjusted Rand Index (ARI) tracks cluster stability, while silhouette scores near 0.16 indicate weak natural separation across student profiles.',
              'Adjusted Rand Index (ARI) subsampel mengukur stabilitas klaster, sedangkan skor siluet di kisaran 0,16 menunjukkan pemisahan alami yang lemah antar profil mahasiswa.',
            )}
          </p>
          <div className="mt-4">
            <ClusteringDiagnosticsChart />
          </div>
        </div>

        <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
          <h2 className="text-[16px] font-semibold text-[var(--text)]">
            {t('Observed Survey Rates by Student Segment (k = 3, n = 3,571)', 'Prevalensi Survei per Segmen Mahasiswa (k = 3, n = 3.571)')}
          </h2>
          <p className="mt-1 text-[13px] leading-[1.6] text-[var(--text-muted)]">
            {t(
              'Outcome rates are descriptive overlays for context only and do not imply that clustering improves prediction.',
              'Tingkat luaran merupakan overlay deskriptif semata untuk konteks dan tidak berarti segmentasi meningkatkan prediksi.',
            )}
          </p>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-[13px]">
              <thead>
                <tr className="border-b border-[var(--border)] text-[var(--text-muted)]">
                  <th className="py-2 pr-3 font-medium">{t('Segment', 'Segmen')}</th>
                  <th className="py-2 pr-3 font-medium">n</th>
                  <th className="py-2 pr-3 font-medium">{t('Positive', 'Positif')}</th>
                  <th className="py-2 pr-3 font-medium">{t('Rate (%)', 'Prevalensi (%)')}</th>
                  <th className="py-2 font-medium">95% Wilson CI</th>
                </tr>
              </thead>
              <tbody>
                {clustering.clusters.map((c) => (
                  <tr
                    key={c.cluster}
                    className="border-b border-[var(--border)]/60 transition-colors hover:bg-[var(--surface-hover)]/50"
                  >
                    <td className="py-2.5 pr-3 font-semibold text-[var(--text)]">
                      {t(`Segment ${c.cluster}`, `Segmen ${c.cluster}`)}
                    </td>
                    <td className="py-2.5 pr-3 font-mono-num">{c.n.toLocaleString()}</td>
                    <td className="py-2.5 pr-3 font-mono-num">{c.yes_count.toLocaleString()}</td>
                    <td className="py-2.5 pr-3 font-mono-num font-semibold text-[var(--text)]">
                      {c.yes_rate_percent.toFixed(1)}%
                    </td>
                    <td className="py-2.5 font-mono-num text-[var(--text-secondary)]">
                      {c.wilson_95_percent}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* Aggregate Subgroup Audit Table */}
      <section className="mt-8 rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
        <h2 className="text-[16px] font-semibold text-[var(--text)]">
          {t('Subgroup Reliability Audit (n >= 100)', 'Audit Reliabilitas Subgrup (n >= 100)')}
        </h2>
        <p className="mt-1 text-[13px] leading-[1.6] text-[var(--text-muted)]">
          {t(
            'Internal validation performance broken down by student subgroup. Strata with n < 100 or fewer than 10 positive/negative cases are suppressed for privacy and statistical reliability.',
            'Performa validasi internal dirinci menurut subgrup mahasiswa. Strata dengan n < 100 atau kurang dari 10 kasus positif/negatif disupresi demi privasi dan reliabilitas statistik.',
          )}
        </p>
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-[13px]">
            <thead>
              <tr className="border-b border-[var(--border)] text-[var(--text-muted)]">
                <th className="py-2 pr-3 font-medium">{t('Feature', 'Fitur')}</th>
                <th className="py-2 pr-3 font-medium">{t('Subgroup', 'Subgrup')}</th>
                <th className="py-2 pr-3 font-medium">{t('n (Positive)', 'n (Positif)')}</th>
                <th className="py-2 pr-3 font-medium">AP</th>
                <th className="py-2 pr-3 font-medium">ROC-AUC</th>
                <th className="py-2 pr-3 font-medium">Brier</th>
                <th className="py-2 font-medium">{t('Sensitivity @ 0.50 (95% CI)', 'Sensitivitas @ 0,50 (95% CI)')}</th>
              </tr>
            </thead>
            <tbody>
              {observatory.subgroup_limitations.rows.map((row) => (
                <tr
                  key={`${row.group_feature}-${row.group}`}
                  className="border-b border-[var(--border)]/60 transition-colors hover:bg-[var(--surface-hover)]/50"
                >
                  <td className="py-2.5 pr-3 text-[var(--text-secondary)]">
                    {humanizeFeatureName(row.group_feature)}
                  </td>
                  <td className="py-2.5 pr-3 font-medium text-[var(--text)]">{row.group}</td>
                  <td className="py-2.5 pr-3 font-mono-num">
                    {row.n} ({row.positive_n})
                  </td>
                  <td className="py-2.5 pr-3 font-mono-num">{row.average_precision.toFixed(3)}</td>
                  <td className="py-2.5 pr-3 font-mono-num">{row.roc_auc.toFixed(3)}</td>
                  <td className="py-2.5 pr-3 font-mono-num">{row.brier_score.toFixed(4)}</td>
                  <td className="py-2.5 font-mono-num">
                    {(row.sensitivity * 100).toFixed(1)}% ({(row.sensitivity_ci_95[0] * 100).toFixed(1)}–
                    {(row.sensitivity_ci_95[1] * 100).toFixed(1)}%)
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  )
}
