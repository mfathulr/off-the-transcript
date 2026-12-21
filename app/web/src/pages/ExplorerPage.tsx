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
          {t(
            'Cohort Structure · Unsupervised Context & Subgroup Audits',
            'Struktur Kohort · Konteks Tak Tersupervisi & Audit Subgrup',
          )}
        </p>
        <h1 className="mt-2 text-[30px] font-bold leading-[1.2] tracking-[-0.02em] text-[var(--text)] md:text-[36px]">
          {t('Student Context Segmentation & Subgroup Audits', 'Segmentasi Konteks Mahasiswa & Audit Subgrup')}
        </h1>
        <p className="mt-3 text-[15px] leading-[1.7] text-[var(--text-secondary)]">
          {t(
            'Exploratory k=3 student context clustering (contextual unsupervised analysis) presented alongside aggregate subgroup reliability audits from 3×5×3 repeated nested cross-validation.',
            'Klastering konteks mahasiswa k=3 yang bersifat eksploratif (analisis kontekstual tak tersupervisi) disajikan bersama audit reliabilitas subgrup agregat dari repeated nested cross-validation 3×5×3.',
          )}
        </p>
      </div>

      {/* Contextual Clustering */}
      <section className="mt-8 grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
          <h2 className="text-[16px] font-semibold text-[var(--text)]">
            {t('Context Clustering Diagnostics (k = 2 to 6)', 'Diagnostik Klastering Konteks (k = 2 hingga 6)')}
          </h2>
          <p className="mt-1 text-[13px] leading-[1.6] text-[var(--text-muted)]">
            {t(
              'Subsample Adjusted Rand Index (ARI) tracks partition stability, while silhouette scores near 0.16 indicate weak geometric separation across student profiles.',
              'Adjusted Rand Index (ARI) subsampel mengukur stabilitas partisi, sedangkan skor siluet di kisaran 0,16 menunjukkan pemisahan geometris yang lemah antar profil mahasiswa.',
            )}
          </p>
          <div className="mt-4">
            <ClusteringDiagnosticsChart />
          </div>
        </div>

        <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
          <h2 className="text-[16px] font-semibold text-[var(--text)]">
            {t('Post-Hoc Survey Outcome Rates by Cluster (k = 3, n = 3,571)', 'Prevalensi Survei Post-Hoc per Klaster (k = 3, n = 3.571)')}
          </h2>
          <p className="mt-1 text-[13px] leading-[1.6] text-[var(--text-muted)]">
            {t(
              'Outcome rates are descriptive post-hoc overlays and do not imply that clustering improves supervised prediction.',
              'Tingkat luaran merupakan overlay deskriptif post-hoc dan tidak berarti klastering meningkatkan performa prediksi tersupervisi.',
            )}
          </p>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-[13px]">
              <thead>
                <tr className="border-b border-[var(--border)] text-[var(--text-muted)]">
                  <th className="py-2 pr-3 font-medium">{t('Cluster', 'Klaster')}</th>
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
                      {t(`Cluster ${c.cluster}`, `Klaster ${c.cluster}`)}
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
          {t(
            'Aggregate Subgroup Performance Audit (n >= 100)',
            'Audit Performa Subgrup Agregat (n >= 100)',
          )}
        </h2>
        <p className="mt-1 text-[13px] leading-[1.6] text-[var(--text-muted)]">
          {t(
            'Out-of-fold performance from the complete selection procedure. Subgroups with n < 100 or fewer than 10 positive/negative cases are suppressed for privacy and statistical reliability.',
            'Performa out-of-fold dari prosedur seleksi lengkap. Subgrup dengan n < 100 atau kurang dari 10 kasus positif/negatif disupresi demi privasi dan reliabilitas statistik.',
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
