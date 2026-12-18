import { useState } from 'react'
import { Bar, BarChart, CartesianGrid, Cell, LabelList, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { CollapsibleSection } from '@/components/CollapsibleSection'
import { DistributionBarChart, InteractionHeatmap, useCompactMobile } from '@/components/ResearchCharts'
import { useLanguage } from '@/context/LanguageContext'
import { getChartPalette, useTheme } from '@/context/ThemeContext'
import { edaAggregates, modelObservatory } from '@/lib/researchData'

type ExplorerSectionKey = 'factor' | 'interaction' | 'archetypes'

export function ExplorerPage() {
  const { theme } = useTheme()
  const { t } = useLanguage()
  const palette = getChartPalette(theme)
  const isMobile = useCompactMobile()

  const interactionLabels: Record<string, string> = {
    gender_relationship: t('Gender × Relationship status', 'Gender × Status hubungan'),
    cgpa_friend_circle: t('CGPA tertile × Friend circle', 'Tertil CGPA × Lingkar teman'),
    relationship_friend_circle: t('Relationship status × Friend circle', 'Status hubungan × Lingkar teman'),
    family_cost: t('Family background × Living cost', 'Ekonomi keluarga × Biaya hidup'),
  }

  const [selectedDistKey, setSelectedDistKey] = useState(edaAggregates.distributions[0]?.key ?? 'relationship_status')
  const [selectedInterKey, setSelectedInterKey] = useState('gender_relationship')
  const [openSections, setOpenSections] = useState<Record<ExplorerSectionKey, boolean>>({
    factor: true,
    interaction: false,
    archetypes: false,
  })

  const openCount = Object.values(openSections).filter(Boolean).length
  const setAllSections = (next: boolean) =>
    setOpenSections({ factor: next, interaction: next, archetypes: next })
  const toggleSection = (key: ExplorerSectionKey, next: boolean) =>
    setOpenSections((prev) => ({ ...prev, [key]: next }))

  const ov = edaAggregates.dataset_overview
  const activeDist =
    edaAggregates.distributions.find((d) => d.key === selectedDistKey) ?? edaAggregates.distributions[0]
  const activeInter = edaAggregates.interactions[selectedInterKey]
  const clusters = modelObservatory.clustering.clusters
  const methods = modelObservatory.clustering.method_comparison
  const chData = [...methods]
    .filter((m) => m.calinski_harabasz > 0)
    .sort((a, b) => a.calinski_harabasz - b.calinski_harabasz)

  return (
    <div className="w-full px-4 py-8 md:px-6 md:py-10 lg:px-8">
      <div className="max-w-[72ch]">
        <p className="text-[13px] font-semibold text-[var(--accent)]">
          {t(
            `Descriptive Analytics · Training Split Only (n=${ov.train_rows.toLocaleString()})`,
            `Analitik Deskriptif · Khusus Data Latih (n=${ov.train_rows.toLocaleString()})`,
          )}
        </p>
        <h1 className="mt-2 text-[32px] font-bold leading-[1.2] text-[var(--text)] md:text-[38px]">
          {t('Data Atlas & Archetypes', 'Atlas Data & Arketipe')}
        </h1>
        <p className="mt-3 text-[15px] leading-[1.7] text-[var(--text-secondary)]">
          {t(
            `Inspect univariate distributions with 95% Wilson confidence intervals, two-way interaction matrices, and unsupervised student archetypes, all computed strictly on the training split with holdout rows (n=${ov.test_rows}) locked away.`,
            `Telusuri distribusi univariat beserta 95% Wilson CI, matriks interaksi dua arah, dan segmentasi arketipe mahasiswa, seluruhnya dihitung ketat di data latih dengan baris holdout (n=${ov.test_rows}) tetap terkunci.`,
          )}
        </p>
      </div>

      <dl
        className="mt-8 grid grid-cols-2 gap-4 rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-4 lg:grid-cols-4 md:p-6"
        style={{ boxShadow: 'var(--shadow-sm)' }}
      >
        <div>
          <dt className="text-[12px] font-medium text-[var(--text-muted)]">
            {t('Total survey records', 'Total data survei')}
          </dt>
          <dd className="mt-1 font-mono-num text-[24px] md:text-[28px] font-bold leading-[1.15] text-[var(--text)]">
            {ov.full_rows.toLocaleString()}
          </dd>
        </div>
        <div>
          <dt className="text-[12px] font-medium text-[var(--text-muted)]">
            {t('Train / Holdout split', 'Split Latih / Holdout')}
          </dt>
          <dd className="mt-1 font-mono-num whitespace-nowrap text-[22px] sm:text-[24px] lg:text-[28px] font-bold leading-[1.15] text-[var(--text)]">
            {ov.train_rows.toLocaleString()} / {ov.test_rows}
          </dd>
        </div>
        <div>
          <dt className="text-[12px] font-medium text-[var(--text-muted)]">
            {t('Recorded Yes baseline', 'Baseline Yes tercatat')}
          </dt>
          <dd className="mt-1 font-mono-num text-[24px] md:text-[28px] font-bold leading-[1.15] text-[var(--accent)]">
            {ov.train_yes_rate_percent.toFixed(1)}%
          </dd>
        </div>
        <div>
          <dt className="text-[12px] font-medium text-[var(--text-muted)]">
            {t('Approved / Excluded cols', 'Kolom Dipakai / Dikecualikan')}
          </dt>
          <dd className="mt-1 font-mono-num text-[24px] md:text-[28px] font-bold leading-[1.15] text-[var(--text)]">
            {ov.modeling_features_count} / {ov.excluded_features.length}
          </dd>
        </div>
      </dl>

      <div className="mt-8 flex flex-wrap items-center justify-between gap-3">
        <span className="text-[14px] text-[var(--text-secondary)]">
          {t(
            `Showing ${openCount} of 3 analytical modules. Click any section header to expand or collapse.`,
            `Menampilkan ${openCount} dari 3 modul analisis. Klik header bagian mana saja untuk membuka atau menutup.`,
          )}
        </span>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setAllSections(true)}
            disabled={openCount === 3}
            className="min-h-[44px] rounded-[8px] border border-[var(--border)] bg-[var(--surface)] px-4 py-2 text-[13px] font-medium text-[var(--text)] hover:border-[var(--border-strong)] hover:bg-[var(--surface-hover)] disabled:opacity-45 transition-colors duration-150"
          >
            {t('Expand all', 'Buka semua')}
          </button>
          <button
            type="button"
            onClick={() => setAllSections(false)}
            disabled={openCount === 0}
            className="min-h-[44px] rounded-[8px] border border-[var(--border)] bg-[var(--surface)] px-4 py-2 text-[13px] font-medium text-[var(--text)] hover:border-[var(--border-strong)] hover:bg-[var(--surface-hover)] disabled:opacity-45 transition-colors duration-150"
          >
            {t('Collapse all', 'Tutup semua')}
          </button>
        </div>
      </div>

      <div className="mt-5 space-y-5">
        <CollapsibleSection
          id="explorer-factor"
          eyebrow={t('Univariate distributions', 'Distribusi univariat')}
          title={t('Factor Explorer', 'Eksplorasi Faktor')}
          summary={t(
            'Inspect recorded prevalence, sample denominators, and 95% Wilson intervals across 7 variables.',
            'Lihat prevalensi tercatat, jumlah sampel, dan 95% Wilson CI pada 7 variabel survei.',
          )}
          badge={t('7 variables', '7 variabel')}
          open={openSections.factor}
          onToggle={(next) => toggleSection('factor', next)}
        >
          <div className="flex flex-wrap gap-2">
            {edaAggregates.distributions.map((dist) => {
              const active = dist.key === selectedDistKey
              const isLeak = dist.key === 'health_condition_leakage'
              return (
                <button
                  key={dist.key}
                  type="button"
                  onClick={() => setSelectedDistKey(dist.key)}
                  className={[
                    'min-h-[44px] rounded-[6px] border px-3.5 py-2 text-[13px] font-medium transition-colors duration-150',
                    active
                      ? 'border-[var(--brand-primary)] bg-[var(--brand-primary)] text-[var(--on-primary)]'
                      : isLeak
                        ? 'border-[var(--warning)]/40 bg-[var(--warning-soft)] text-[var(--warning)] hover:border-[var(--border-strong)]'
                        : 'border-[var(--border)] bg-[var(--surface-subtle)] text-[var(--text)] hover:border-[var(--border-strong)]',
                  ].join(' ')}
                >
                  {dist.key === 'relationship_status'
                    ? t('Relationship status', 'Status hubungan')
                    : dist.key === 'friend_circle'
                      ? t('Friend circle', 'Lingkar pertemanan')
                      : dist.key === 'family_background'
                        ? t('Family background', 'Ekonomi keluarga')
                        : dist.key === 'cgpa_quantiles'
                          ? t('CGPA quintiles', 'Kuintil CGPA')
                          : dist.key === 'cost_quantiles'
                            ? t('Living cost quintiles', 'Kuintil biaya hidup')
                            : dist.key === 'home_division'
                              ? t('Home division (excluded)', 'Wilayah asal (dikecualikan)')
                              : t('Health condition (leakage)', 'Kondisi kesehatan (leakage)')}
                </button>
              )
            })}
          </div>

          {activeDist ? (
            <div className="mt-6 border-t border-[var(--border)] pt-5">
              <h3 className="text-[18px] font-semibold text-[var(--text)]">{activeDist.title}</h3>
              <p className="mt-1 text-[14px] text-[var(--text-secondary)]">{activeDist.description}</p>
              {activeDist.key === 'health_condition_leakage' ? (
                <div className="mt-3 rounded-[8px] border border-[var(--warning)]/40 bg-[var(--warning-soft)] px-3.5 py-2.5 text-[13px] text-[var(--warning)]">
                  <strong>{t('Excluded for target leakage:', 'Dikecualikan karena target leakage:')}</strong>{' '}
                  {t(
                    '100% of Critical (512/512) and 0% of Good (0/948) records align deterministically with the label, creating an illusory 0.999 CV ROC-AUC if included.',
                    '100% catatan Critical (512/512) dan 0% Good (0/948) memetakan target secara deterministik, menciptakan ilusi 0,999 CV ROC-AUC jika ikut dimodelkan.',
                  )}
                </div>
              ) : null}
              <div className="mt-5">
                <DistributionBarChart
                  distribution={activeDist}
                  tone={activeDist.key === 'health_condition_leakage' ? 'danger' : 'primary'}
                />
              </div>
            </div>
          ) : null}
        </CollapsibleSection>

        <CollapsibleSection
          id="explorer-interaction"
          eyebrow={t('Joint socio-academic strata', 'Strata gabungan sosio-akademik')}
          title={t('Two-Way Interaction Atlas', 'Atlas Interaksi Dua Arah')}
          summary={t(
            'Explore joint prevalence matrices across Gender × Relationship, CGPA × Friend Circle, and Family × Cost.',
            'Telusuri matriks prevalensi gabungan pada Gender × Hubungan, CGPA × Lingkar Teman, dan Ekonomi × Biaya.',
          )}
          badge={t('4 matrices', '4 matriks')}
          open={openSections.interaction}
          onToggle={(next) => toggleSection('interaction', next)}
        >
          <div className="flex flex-wrap gap-2">
            {Object.entries(interactionLabels).map(([key, label]) => (
              <button
                key={key}
                type="button"
                onClick={() => setSelectedInterKey(key)}
                className={[
                  'min-h-[44px] rounded-[6px] border px-3.5 py-2 text-[13px] font-medium transition-colors duration-150',
                  selectedInterKey === key
                    ? 'border-[var(--brand-primary)] bg-[var(--brand-primary)] text-[var(--on-primary)]'
                    : 'border-[var(--border)] bg-[var(--surface-subtle)] text-[var(--text)] hover:border-[var(--border-strong)]',
                ].join(' ')}
              >
                {label}
              </button>
            ))}
          </div>

          {activeInter ? (
            <div className="mt-6 border-t border-[var(--border)] pt-5">
              <h3 className="text-[18px] font-semibold text-[var(--text)]">{interactionLabels[selectedInterKey]}</h3>
              <p className="mt-1 text-[14px] text-[var(--text-secondary)]">{activeInter.description}</p>
              <div className="mt-5">
                <InteractionHeatmap matrix={activeInter} />
              </div>
            </div>
          ) : null}
        </CollapsibleSection>

        <CollapsibleSection
          id="explorer-archetypes"
          eyebrow={t('Unsupervised segmentation', 'Segmentasi tanpa supervisi')}
          title={t('Student Archetypes & Clustering Benchmark', 'Arketipe Mahasiswa & Benchmark Clustering')}
          summary={t(
            'Compare KMeans (K=3) student archetypes and 9 clustering algorithms evaluated across Euclidean and Gower spaces.',
            'Bandingkan 3 arketipe KMeans (K=3) dan 9 algoritma clustering di ruang Euclidean maupun Gower.',
          )}
          badge={t('K=3 · 9 methods', 'K=3 · 9 metode')}
          open={openSections.archetypes}
          onToggle={(next) => toggleSection('archetypes', next)}
        >
          <p className="max-w-[72ch] text-[15px] leading-[1.65] text-[var(--text-secondary)]">
            {t(
              'Unsupervised segmentation across 9 algorithms on the 10 approved baseline predictors (without using the Depression target during fitting). Archetypes describe shared demographic/academic structure, never clinical diagnoses.',
              'Segmentasi tanpa supervisi across 9 algoritma pada 10 prediktor baseline (tanpa menyentuh target Depression saat fitting). Arketipe menggambarkan struktur demografis/akademik, bukan diagnosis klinis.',
            )}
          </p>

          <div className="mt-5 grid grid-cols-1 gap-4 md:grid-cols-3">
            {clusters.map((c) => (
              <div key={c.cluster} className="rounded-[10px] bg-[var(--surface-subtle)] p-5">
                <div className="flex items-baseline justify-between">
                  <span className="text-[13px] font-semibold text-[var(--accent)]">
                    {t(`Archetype ${c.cluster + 1}`, `Arketipe ${c.cluster + 1}`)}
                  </span>
                  <span className="font-mono-num text-[12px] text-[var(--text-muted)]">
                    n={c.n.toLocaleString()} ({c.share_percent.toFixed(1)}%)
                  </span>
                </div>
                <div className="mt-3 font-mono-num text-[28px] font-bold leading-[1.15] text-[var(--text)]">
                  {c.yes_rate_percent.toFixed(1)}%
                </div>
                <div className="text-[12px] text-[var(--text-secondary)]">
                  {t('Observed Depression=Yes', 'Prevalensi Depression=Yes')} (95% CI {c.wilson_95_percent}%)
                </div>
                <dl className="mt-4 grid grid-cols-2 gap-2.5 border-t border-[var(--border)] pt-4 text-[12px]">
                  <div>
                    <dt className="text-[var(--text-muted)]">{t('Median age', 'Median usia')}</dt>
                    <dd className="font-mono-num font-semibold text-[var(--text)]">
                      {c.age_median} {t('yrs', 'thn')}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-[var(--text-muted)]">{t('Median semester', 'Median semester')}</dt>
                    <dd className="font-mono-num font-semibold text-[var(--text)]">Sem {c.semester_median}</dd>
                  </div>
                  <div>
                    <dt className="text-[var(--text-muted)]">Median CGPA</dt>
                    <dd className="font-mono-num font-semibold text-[var(--text)]">{c.cgpa_median.toFixed(2)}</dd>
                  </div>
                  <div>
                    <dt className="text-[var(--text-muted)]">{t('Median cost (BDT)', 'Median biaya (BDT)')}</dt>
                    <dd className="font-mono-num font-semibold text-[var(--text)]">
                      {Math.round(c.cost_median).toLocaleString()}
                    </dd>
                  </div>
                </dl>
              </div>
            ))}
          </div>

          <div className="mt-6 grid grid-cols-1 gap-8 border-t border-[var(--border)] pt-6 lg:grid-cols-[0.95fr_1.05fr]">
            <div>
              <h3 className="text-[16px] font-semibold text-[var(--text)]">
                {t(
                  'Calinski-Harabasz separation across 9 clustering methods',
                  'Skor separasi Calinski-Harabasz pada 9 metode clustering',
                )}
              </h3>
              <p className="mt-1 text-[13px] text-[var(--text-secondary)]">
                {t(
                  'Higher Calinski-Harabasz indicates stronger between-cluster variance; density methods show high noise.',
                  'Nilai Calinski-Harabasz lebih tinggi menandakan separasi antar-cluster lebih tegas; metode berbasis densitas menghasilkan rasio noise tinggi.',
                )}
              </p>
              <div className="mt-4">
                {isMobile ? (
                  <div className="space-y-3" role="img" aria-label="Calinski-Harabasz scores">
                    {chData.map((entry) => {
                      const maxCh = Math.max(...chData.map((m) => m.calinski_harabasz), 1)
                      const barFill = entry.method.startsWith('KMeans')
                        ? palette.primary
                        : entry.noise_percent > 20
                          ? palette.semantic.elevated
                          : palette.secondary
                      return (
                        <div key={entry.method} className="space-y-1">
                          <div className="flex items-baseline justify-between gap-2 text-[12px]">
                            <span className="font-medium text-[var(--text)]">{entry.method}</span>
                            <span className="font-mono-num font-semibold text-[var(--text)] shrink-0">
                              {entry.calinski_harabasz.toFixed(0)}
                            </span>
                          </div>
                          <div className="h-2.5 w-full overflow-hidden rounded-full bg-[var(--surface-subtle)]">
                            <div
                              style={{ width: `${(entry.calinski_harabasz / maxCh) * 100}%`, backgroundColor: barFill }}
                              className="h-full rounded-full"
                            />
                          </div>
                        </div>
                      )
                    })}
                  </div>
                ) : (
                  <ResponsiveContainer width="100%" height={270}>
                    <BarChart data={chData} layout="vertical" margin={{ top: 4, right: 44, left: 6, bottom: 4 }}>
                      <CartesianGrid horizontal={false} stroke={palette.grid} strokeDasharray="3 3" />
                      <XAxis
                        type="number"
                        tick={{ fontSize: 11, fill: palette.axis, fontFamily: 'JetBrains Mono' }}
                        axisLine={{ stroke: palette.grid }}
                        tickLine={false}
                      />
                      <YAxis
                        type="category"
                        dataKey="method"
                        width={165}
                        tick={{ fontSize: 12, fill: palette.text }}
                        axisLine={false}
                        tickLine={false}
                      />
                      <Tooltip
                        cursor={{ fill: palette.cursorFill }}
                        contentStyle={{
                          backgroundColor: 'var(--chart-tooltip-bg)',
                          color: 'var(--chart-tooltip-text)',
                          borderColor: 'var(--border)',
                          borderRadius: '8px',
                          fontSize: '12px',
                        }}
                      />
                      <Bar dataKey="calinski_harabasz" radius={[0, 4, 4, 0]} barSize={18} isAnimationActive={false}>
                        {chData.map((entry) => (
                          <Cell
                            key={entry.method}
                            fill={
                              entry.method.startsWith('KMeans')
                                ? palette.primary
                                : entry.noise_percent > 20
                                  ? palette.semantic.elevated
                                  : palette.secondary
                            }
                          />
                        ))}
                        <LabelList
                          dataKey="calinski_harabasz"
                          position="right"
                          formatter={(v: number) => v.toFixed(0)}
                          style={{ fontSize: 11, fill: palette.text, fontFamily: 'JetBrains Mono' }}
                        />
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                )}
              </div>
            </div>

            <div className="overflow-x-auto border-t border-[var(--border)] pt-5 lg:border-t-0 lg:border-l lg:pt-0 lg:pl-8">
              <h3 className="mb-3 text-[16px] font-semibold text-[var(--text)]">
                {t('9-Method Clustering Benchmark Table', 'Tabel Perbandingan 9 Metode Clustering')}
              </h3>
              <table className="w-full min-w-[500px] border-collapse text-left text-[13px]">
                <thead>
                  <tr className="border-b border-[var(--border)] bg-[var(--surface)] text-[12px] font-semibold text-[var(--text)]">
                    <th className="px-2.5 py-2.5">{t('Method', 'Metode')}</th>
                    <th className="px-2.5 py-2.5">{t('Family', 'Kelompok')}</th>
                    <th className="px-2.5 py-2.5 text-right">k</th>
                    <th className="px-2.5 py-2.5 text-right">Silhouette</th>
                    <th className="px-2.5 py-2.5 text-right">Noise %</th>
                    <th className="px-2.5 py-2.5 text-right">{t('Yes spread', 'Rentang Yes')}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border)]/70">
                  {methods.map((m) => (
                    <tr
                      key={m.method}
                      className={m.method.startsWith('KMeans') ? 'bg-[var(--accent-soft)]/50 font-semibold' : ''}
                    >
                      <td className="px-2.5 py-2 text-[var(--text)]">{m.method}</td>
                      <td className="px-2.5 py-2 text-[var(--text-secondary)]">{m.family}</td>
                      <td className="px-2.5 py-2 text-right font-mono-num">{m.n_clusters}</td>
                      <td className="px-2.5 py-2 text-right font-mono-num">{m.silhouette_score.toFixed(3)}</td>
                      <td className="px-2.5 py-2 text-right font-mono-num">{m.noise_percent.toFixed(1)}%</td>
                      <td className="px-2.5 py-2 text-right font-mono-num">{m.yes_rate_range_pp.toFixed(1)} pp</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </CollapsibleSection>
      </div>
    </div>
  )
}
