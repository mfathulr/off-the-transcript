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
            '6. Student Context Segmentation & Subgroup Stratification',
            '6. Segmentasi Konteks Mahasiswa & Stratifikasi Subgrup',
          )}
        </p>
        <h1 className="mt-2 text-[30px] font-bold leading-[1.2] text-[var(--text)] md:text-[36px]">
          {t('Data & Context Segmentation', 'Data & Segmentasi Konteks')}
        </h1>
        <p className="mt-3 text-[15px] leading-[1.7] text-[var(--text-secondary)]">
          {t(
            'Unsupervised student context clustering (historical v1 development analysis, k=3) alongside aggregate subgroup performance from the canonical repeated nested CV.',
            'Klastering konteks mahasiswa tak tersupervisi (analisis pengembangan v1 historis, k=3) bersama performa subgrup agregat dari repeated nested CV kanonis.',
          )}
        </p>
      </div>

      {/* Contextual Clustering */}
      <section className="mt-8 grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
          <h2 className="text-[16px] font-semibold text-[var(--text)]">
            {t('K-Means Cluster Diagnostics (k=2..6, Historical v1 Context)', 'Diagnostik Klaster K-Means (k=2..6, Konteks v1 Historis)')}
          </h2>
          <p className="mt-1 text-[13px] text-[var(--text-muted)]">
            {clustering.interpretation}
          </p>
          <div className="mt-4">
            <ClusteringDiagnosticsChart />
          </div>
        </div>

        <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-5">
          <h2 className="text-[16px] font-semibold text-[var(--text)]">
            {t('Post-Hoc Survey Outcome Rates by Cluster (k=3, n=3,571)', 'Tingkat Luaran Survei Post-Hoc per Klaster (k=3, n=3.571)')}
          </h2>
          <p className="mt-1 text-[13px] text-[var(--text-muted)]">
            {t(
              'Outcome rates are post-hoc descriptive overlays and do not imply clustering improves prediction.',
              'Tingkat luaran adalah overlay deskriptif post-hoc dan tidak berarti klastering meningkatkan prediksi.',
            )}
          </p>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-[13px]">
              <thead>
                <tr className="border-b border-[var(--border)] text-[var(--text-muted)]">
                  <th className="py-2 pr-3 font-medium">{t('Cluster', 'Klaster')}</th>
                  <th className="py-2 pr-3 font-medium">n</th>
                  <th className="py-2 pr-3 font-medium">Yes</th>
                  <th className="py-2 pr-3 font-medium">{t('Rate (%)', 'Tingkat (%)')}</th>
                  <th className="py-2 font-medium">95% Wilson CI</th>
                </tr>
              </thead>
              <tbody>
                {clustering.clusters.map((c) => (
                  <tr key={c.cluster} className="border-b border-[var(--border)]/60">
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
            'Aggregate Subgroup Performance (Complete Procedure · Repeat 0 · n >= 100)',
            'Performa Subgrup Agregat (Prosedur Lengkap · Repeat 0 · n >= 100)',
          )}
        </h2>
        <p className="mt-1 text-[13px] text-[var(--text-muted)]">
          {t(
            'Small cells with n < 100 or fewer than 10 positive/negative observations are suppressed for privacy and statistical reliability.',
            'Sel kecil dengan n < 100 atau kurang dari 10 observasi positif/negatif disupresi demi privasi dan reliabilitas statistik.',
          )}
        </p>
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-[13px]">
            <thead>
              <tr className="border-b border-[var(--border)] text-[var(--text-muted)]">
                <th className="py-2 pr-3 font-medium">{t('Feature', 'Fitur')}</th>
                <th className="py-2 pr-3 font-medium">{t('Subgroup', 'Subgrup')}</th>
                <th className="py-2 pr-3 font-medium">n (Yes)</th>
                <th className="py-2 pr-3 font-medium">AP</th>
                <th className="py-2 pr-3 font-medium">ROC-AUC</th>
                <th className="py-2 pr-3 font-medium">Brier</th>
                <th className="py-2 font-medium">{t('Sensitivity @ 0.50', 'Sensitivitas @ 0.50')}</th>
              </tr>
            </thead>
            <tbody>
              {observatory.subgroup_limitations.rows.map((row) => (
                <tr key={`${row.group_feature}-${row.group}`} className="border-b border-[var(--border)]/60">
                  <td className="py-2 pr-3 text-[var(--text-secondary)]">
                    {humanizeFeatureName(row.group_feature)}
                  </td>
                  <td className="py-2 pr-3 font-medium text-[var(--text)]">{row.group}</td>
                  <td className="py-2 pr-3 font-mono-num">
                    {row.n} ({row.positive_n})
                  </td>
                  <td className="py-2 pr-3 font-mono-num">{row.average_precision.toFixed(3)}</td>
                  <td className="py-2 pr-3 font-mono-num">{row.roc_auc.toFixed(3)}</td>
                  <td className="py-2 pr-3 font-mono-num">{row.brier_score.toFixed(4)}</td>
                  <td className="py-2 font-mono-num">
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
