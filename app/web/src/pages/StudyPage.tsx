import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, FlaskConical } from 'lucide-react'
import { CollapsibleSection } from '@/components/CollapsibleSection'
import {
  ContextGradientChart,
  DistributionBarChart,
  InteractionHeatmap,
  OddsRatioForestPlot,
} from '@/components/ResearchCharts'
import { useLanguage } from '@/context/LanguageContext'
import { edaAggregates, modelObservatory } from '@/lib/researchData'

type StudySectionKey = 'finding1' | 'finding2' | 'finding3' | 'multivariate'

export function StudyPage() {
  const { t } = useLanguage()
  const [openSections, setOpenSections] = useState<Record<StudySectionKey, boolean>>({
    finding1: true,
    finding2: false,
    finding3: false,
    multivariate: false,
  })

  const openCount = Object.values(openSections).filter(Boolean).length
  const setAllSections = (next: boolean) =>
    setOpenSections({
      finding1: next,
      finding2: next,
      finding3: next,
      multivariate: next,
    })
  const toggleSection = (key: StudySectionKey, next: boolean) =>
    setOpenSections((prev) => ({ ...prev, [key]: next }))

  const ov = edaAggregates.dataset_overview
  const relDist = edaAggregates.distributions.find((d) => d.key === 'relationship_status')
  const genderRel = edaAggregates.interactions.gender_relationship
  const cgpaFriend = edaAggregates.interactions.cgpa_friend_circle
  const holdout = modelObservatory.holdout_metrics

  return (
    <div className="w-full px-4 md:px-6 lg:px-8">
      <section className="grid grid-cols-1 gap-10 border-b border-[var(--border)] py-8 md:py-12 lg:grid-cols-[1.05fr_0.95fr] lg:items-start lg:gap-12">
        <div className="max-w-[68ch]">
          <p className="text-[13px] font-semibold text-[var(--accent)]">
            {t(
              'Independent Data Science Study · University Student Mental Health',
              'Studi Sains Data Independen · Kesehatan Mental Mahasiswa',
            )}
          </p>
          <h1 className="mt-3 text-[34px] font-bold leading-[1.12] text-[var(--text)] sm:text-[42px] lg:text-[48px]">
            {t('Beyond grades. Beneath the surface.', 'Lebih dari sekadar nilai. Membaca konteks mahasiswa.')}
          </h1>
          <p className="mt-4 max-w-[65ch] text-[16px] leading-[1.7] text-[var(--text-secondary)]">
            {t(
              'An end-to-end statistical and machine learning investigation of academic and social factors associated with recorded depression outcomes across ',
              'Investigasi statistik dan machine learning menyeluruh atas faktor akademik dan sosial yang berasosiasi dengan luaran depresi tercatat pada ',
            )}
            <span className="font-mono-num font-semibold text-[var(--text)]">{ov.full_rows.toLocaleString()}</span>{' '}
            {t(
              'university survey records. Built as an evidence-led research product, not a clinical diagnostic tool.',
              'data survei mahasiswa. Dirancang sebagai showcase riset berbasis bukti, bukan alat diagnosis klinis.',
            )}
          </p>

          <div className="mt-7 flex flex-wrap items-center gap-3">
            <Link
              to="/lab"
              className="inline-flex min-h-[44px] items-center gap-2 rounded-[8px] bg-[var(--brand-primary)] px-5 py-2.5 text-[14px] font-semibold text-[var(--on-primary)] no-underline hover:bg-[var(--brand-primary-hover)] transition-colors duration-150"
            >
              <FlaskConical className="h-4 w-4" aria-hidden="true" />
              {t('Open Screening Lab', 'Buka Lab Simulasi')}
            </Link>
            <Link
              to="/observatory"
              className="inline-flex min-h-[44px] items-center gap-1.5 rounded-[8px] border border-[var(--border-strong)] bg-[var(--surface)] px-5 py-2.5 text-[14px] font-medium text-[var(--text)] no-underline hover:bg-[var(--surface-hover)] transition-colors duration-150"
            >
              {t('Inspect Technical Dossier', 'Lihat Dossier Teknis')}
              <ArrowRight className="h-4 w-4 text-[var(--accent)]" aria-hidden="true" />
            </Link>
          </div>

          <dl className="mt-8 grid grid-cols-2 gap-x-6 gap-y-4 border-t border-[var(--border)] pt-6 sm:grid-cols-4">
            <div>
              <dt className="text-[12px] font-medium text-[var(--text-muted)]">
                {t('Survey records', 'Data survei')}
              </dt>
              <dd className="mt-1 font-mono-num text-[24px] md:text-[28px] font-bold leading-[1.15] text-[var(--text)]">
                {ov.full_rows.toLocaleString()}
              </dd>
              <dd className="mt-0.5 text-[12px] text-[var(--text-muted)]">
                {ov.train_rows.toLocaleString()} train / {ov.test_rows} holdout
              </dd>
            </div>
            <div>
              <dt className="text-[12px] font-medium text-[var(--text-muted)]">Holdout ROC-AUC</dt>
              <dd className="mt-1 font-mono-num text-[24px] md:text-[28px] font-bold leading-[1.15] text-[var(--text)]">
                {holdout.roc_auc.toFixed(4)}
              </dd>
              <dd className="mt-0.5 text-[12px] text-[var(--text-muted)]">
                PR-AUC {holdout.average_precision.toFixed(4)}
              </dd>
            </div>
            <div>
              <dt className="text-[12px] font-medium text-[var(--text-muted)]">
                {t('Benchmarked models', 'Model diuji')}
              </dt>
              <dd className="mt-1 font-mono-num text-[24px] md:text-[28px] font-bold leading-[1.15] text-[var(--text)]">
                {modelObservatory.repeated_cv_comparison.length}
              </dd>
              <dd className="mt-0.5 text-[12px] text-[var(--text-muted)]">
                + {modelObservatory.clustering.method_comparison.length}{' '}
                {t('clustering methods', 'metode clustering')}
              </dd>
            </div>
            <div>
              <dt className="text-[12px] font-medium text-[var(--text-muted)]">
                {t('Score policy', 'Kebijakan skor')}
              </dt>
              <dd className="mt-1 font-mono-num text-[24px] md:text-[28px] font-bold leading-[1.15] text-[var(--text)]">
                {t('3 bands', '3 zona')}
              </dd>
              <dd className="mt-0.5 text-[12px] whitespace-nowrap text-[var(--text-muted)]">
                &lt;0.20 · &lt;0.35 · &gt;=0.35
              </dd>
            </div>
          </dl>
        </div>

        <figure
          className="rounded-[16px] border border-[var(--border)] bg-[var(--surface)] p-5 md:p-6"
          style={{ boxShadow: 'var(--shadow-sm)' }}
        >
          <div className="flex items-baseline justify-between gap-3">
            <h2 className="text-[19px] md:text-[20px] font-bold leading-[1.25] text-[var(--text)]">
              {t(
                'Recorded rates diverge sharply across social strata',
                'Prevalensi tercatat berbeda tajam antar strata sosial',
              )}
            </h2>
            <span className="shrink-0 whitespace-nowrap font-mono-num text-[12px] text-[var(--text-muted)]">
              {t(`Train split, n=${ov.train_rows.toLocaleString()}`, `Data latih, n=${ov.train_rows.toLocaleString()}`)}
            </span>
          </div>
          <p className="mt-1.5 text-[14px] leading-relaxed text-[var(--text-secondary)]">
            {t(
              'Observed Depression=Yes prevalence spans 8.6% to 44.5% across relationship and friend-circle strata: a 35.9 percentage-point spread before modeling.',
              'Prevalensi tercatat Depression=Yes merentang dari 8,6% hingga 44,5% menurut status hubungan dan lingkar pertemanan: selisih 35,9 poin persentase sebelum pemodelan.',
            )}
          </p>
          <div className="mt-4">
            <ContextGradientChart />
          </div>
          <figcaption className="mt-2 border-t border-[var(--border)] pt-3 text-[12px] text-[var(--text-muted)]">
            {t(
              'Observational convenience survey; hover any bar for exact 95% Wilson confidence intervals.',
              'Survei observasional non-acak; arahkan kursor pada batang grafik untuk melihat 95% Wilson CI.',
            )}
          </figcaption>
        </figure>
      </section>

      <div
        role="note"
        className="mt-8 rounded-[10px] border border-[var(--warning)]/35 bg-[var(--warning-soft)] px-4 py-3 text-[14px] text-[var(--warning)]"
      >
        <strong>{t('Research scope:', 'Batasan riset:')}</strong>{' '}
        {t(
          'All findings reflect observational associations in university survey data and an uncalibrated Random Forest simulation. Outputs must never be interpreted as clinical diagnosis or used for administrative decisions.',
          'Seluruh temuan mencerminkan asosiasi observasional dalam data survei mahasiswa serta simulasi Random Forest belum terkalibrasi. Hasil tidak boleh ditafsirkan sebagai diagnosis klinis atau dasar keputusan administratif.',
        )}
      </div>

      <div className="mt-8 flex flex-wrap items-center justify-between gap-3">
        <span className="text-[14px] text-[var(--text-secondary)]">
          {t(
            `Showing ${openCount} of 4 empirical sections. Click any section header to expand or collapse.`,
            `Menampilkan ${openCount} dari 4 bagian empiris. Klik header bagian mana saja untuk membuka atau menutup.`,
          )}
        </span>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setAllSections(true)}
            disabled={openCount === 4}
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
          id="study-finding-1"
          eyebrow={t('Finding one · Transcript vs. social context', 'Temuan pertama · Transkrip vs. konteks sosial')}
          title={t(
            'Academic grades show modest separation compared with social context.',
            'Nilai akademik hanya memberi pemisahan tipis dibanding konteks sosial.',
          )}
          summary={t(
            'Median CGPA differs by -0.08 across groups vs. a 24.6 pp spread across relationship status (11.4% to 36.0%).',
            'Median CGPA hanya berbeda -0,08 antar kelompok dibanding selisih 24,6 pp pada status hubungan (11,4% ke 36,0%).',
          )}
          badge="Cramér's V = 0.264"
          badgeVariant="status"
          open={openSections.finding1}
          onToggle={(next) => toggleSection('finding1', next)}
        >
          <div className="grid grid-cols-1 gap-8 lg:grid-cols-[0.85fr_1.15fr] lg:items-start lg:gap-10">
            <div className="max-w-[60ch]">
              <p className="text-[15px] leading-[1.7] text-[var(--text-secondary)]">
                {t(
                  `Across the ${ov.train_rows.toLocaleString()} training records, median CGPA differs by only −0.08 between recorded outcome groups (rank-biserial −0.116). By contrast, recorded Depression=Yes prevalence shifts from 11.4% among students reporting In a Relationship (n=1,173) to 36.0% among Single students (n=2,233).`,
                  `Pada ${ov.train_rows.toLocaleString()} data latih, median CGPA hanya berbeda −0,08 antar kelompok luaran (rank-biserial −0,116). Sebaliknya, prevalensi tercatat Depression=Yes berpindah dari 11,4% pada mahasiswa berstatus In a Relationship (n=1.173) menjadi 36,0% pada mahasiswa Single (n=2.233).`,
                )}
              </p>
              <p className="mt-3 text-[14px] leading-[1.65] text-[var(--text-muted)]">
                {t(
                  'This pattern does not imply that relationship status causes or prevents depression; rather, transcript metrics alone miss substantial social variance present in the survey.',
                  'Pola ini tidak berarti status hubungan menyebabkan atau mencegah depresi; metrik transkrip akademik saja tidak menangkap variasi sosial yang tampak dalam survei.',
                )}
              </p>
            </div>

            <div className="border-t border-[var(--border)] pt-5 lg:border-t-0 lg:border-l lg:pt-0 lg:pl-8">
              <div className="mb-3 flex items-baseline justify-between gap-2">
                <h3 className="text-[16px] font-semibold text-[var(--text)]">
                  {t('Observed Depression=Yes rate by relationship status', 'Prevalensi Depression=Yes menurut status hubungan')}
                </h3>
                <span className="font-mono-num text-[12px] text-[var(--text-muted)]">n=3,571 train</span>
              </div>
              {relDist ? <DistributionBarChart distribution={relDist} /> : null}
            </div>
          </div>
        </CollapsibleSection>

        <CollapsibleSection
          id="study-finding-2"
          eyebrow={t('Finding two · Confounding reversal', 'Temuan kedua · Reversal confounding')}
          title={t(
            'Aggregate gender parity hides a relationship-composition reversal.',
            'Paritas gender agregat menyembunyikan pembalikan pola saat distratifikasi status hubungan.',
          )}
          summary={t(
            'Within In a Relationship, 0/214 male records carry Depression=Yes vs. 13.9% of 959 female records.',
            'Dalam strata In a Relationship, 0/214 catatan laki-laki berlabel Yes dibanding 13,9% dari 959 perempuan.',
          )}
          badge="Holm LRT p < 0.001"
          badgeVariant="status"
          open={openSections.finding2}
          onToggle={(next) => toggleSection('finding2', next)}
        >
          <div className="grid grid-cols-1 gap-8 lg:grid-cols-[0.85fr_1.15fr] lg:items-start lg:gap-10">
            <div className="max-w-[60ch]">
              <p className="text-[15px] leading-[1.7] text-[var(--text-secondary)]">
                {t(
                  'At the aggregate level, male and female respondents appear nearly identical in recorded prevalence. Stratifying by relationship status resolves a classic confounding reversal (Holm-corrected interaction LRT p < 0.001): within In a Relationship, zero of 214 male records carry Depression=Yes versus 13.9% of 959 female records, while male respondents represent a higher share of the Single stratum.',
                  'Di tingkat agregat, responden laki-laki dan perempuan tampak hampir setara. Ketika distratifikasi berdasarkan status hubungan, terungkap pola confounding klasik (Holm LRT p < 0,001): pada kelompok In a Relationship, 0 dari 214 catatan laki-laki tercatat Depression=Yes dibanding 13,9% dari 959 perempuan, sementara proporsi laki-laki lebih tinggi di kelompok Single.',
                )}
              </p>
              <p className="mt-3 text-[14px] leading-[1.65] text-[var(--text-muted)]">
                {t(
                  'Because this is a convenience sample with non-uniform composition across groups, subgroup rates reflect sample structure and reporting patterns, not biological or causal gender effects.',
                  'Karena data berasal dari sampel konveniensi dengan komposisi kelompok yang tidak seragam, angka subgrup mencerminkan struktur sampel dan pola pelaporan, bukan efek kausal gender.',
                )}
              </p>
            </div>

            <div className="border-t border-[var(--border)] pt-5 lg:border-t-0 lg:border-l lg:pt-0 lg:pl-8">
              <div className="mb-3 flex items-baseline justify-between gap-2">
                <h3 className="text-[16px] font-semibold text-[var(--text)]">
                  {t('Gender × Relationship status', 'Gender × Status hubungan')}
                </h3>
                <span className="font-mono-num text-[12px] text-[var(--text-muted)]">Holm LRT p &lt; 0.001</span>
              </div>
              {genderRel ? <InteractionHeatmap matrix={genderRel} /> : null}
            </div>
          </div>
        </CollapsibleSection>

        <CollapsibleSection
          id="study-finding-3"
          eyebrow={t('Finding three · Conditional association', 'Temuan ketiga · Asosiasi kondisional')}
          title={t(
            'Friend-circle status aligns with wide prevalence gaps in lower CGPA strata.',
            'Lingkar pertemanan selaras dengan selisih prevalensi besar di kelompok CGPA rendah.',
          )}
          summary={t(
            'In the lowest CGPA tertile, prevalence shifts from 44.5% (no friend circle) to 26.9% (has friend circle).',
            'Pada tertil CGPA terendah, prevalensi bergeser dari 44,5% (tanpa lingkar teman) menjadi 26,9% (memiliki lingkar teman).',
          )}
          badge="Holm LRT p = 0.0117"
          badgeVariant="status"
          open={openSections.finding3}
          onToggle={(next) => toggleSection('finding3', next)}
        >
          <div className="grid grid-cols-1 gap-8 lg:grid-cols-[0.85fr_1.15fr] lg:items-start lg:gap-10">
            <div className="max-w-[60ch]">
              <p className="text-[15px] leading-[1.7] text-[var(--text-secondary)]">
                {t(
                  'Friend-circle status is associated with differences in recorded positive-label rates across CGPA groups (interaction Holm p = 0.0117). Within the lowest CGPA tertile, students reporting no active friend circle show 44.5% recorded prevalence (n=366) compared with 26.9% among those reporting a friend circle (n=826).',
                  'Status lingkar pertemanan berasosiasi dengan perbedaan prevalensi di seluruh kelompok CGPA (interaksi Holm p = 0,0117). Pada tertil CGPA terendah, mahasiswa tanpa lingkar teman aktif menunjukkan prevalensi tercatat 44,5% (n=366) dibanding 26,9% pada mereka yang memiliki lingkar teman (n=826).',
                )}
              </p>
              <p className="mt-3 text-[14px] leading-[1.65] text-[var(--text-muted)]">
                {t(
                  'Observational survey evidence cannot distinguish whether peer networks protect against distress or whether distress leads to social withdrawal.',
                  'Bukti survei observasional tidak dapat membedakan apakah dukungan pertemanan bersifat protektif atau apakah distress memicu penarikan diri sosial.',
                )}
              </p>
            </div>

            <div className="border-t border-[var(--border)] pt-5 lg:border-t-0 lg:border-l lg:pt-0 lg:pl-8">
              <div className="mb-3 flex items-baseline justify-between gap-2">
                <h3 className="text-[16px] font-semibold text-[var(--text)]">
                  {t('CGPA tertile × Active friend circle', 'Tertil CGPA × Lingkar pertemanan aktif')}
                </h3>
                <span className="font-mono-num text-[12px] text-[var(--text-muted)]">Holm LRT p = 0.0117</span>
              </div>
              {cgpaFriend ? <InteractionHeatmap matrix={cgpaFriend} /> : null}
            </div>
          </div>
        </CollapsibleSection>

        <CollapsibleSection
          id="study-multivariate"
          eyebrow={t('Multivariate statistical evidence', 'Bukti statistik multivariat')}
          title={t(
            'Adjusted odds ratios and Holm-Bonferroni interaction tests.',
            'Adjusted odds ratios dan uji interaksi Holm-Bonferroni.',
          )}
          summary={t(
            'HC3 logistic GLM forest plot across all 10 approved predictors alongside 6 interaction LRTs.',
            'Forest plot logistic GLM HC3 pada 10 prediktor terverifikasi beserta 6 uji interaksi LRT.',
          )}
          badge={t('10 predictors · 6 LRTs', '10 prediktor · 6 LRT')}
          open={openSections.multivariate}
          onToggle={(next) => toggleSection('multivariate', next)}
        >
          <p className="max-w-[72ch] text-[15px] leading-[1.7] text-[var(--text-secondary)]">
            {t(
              `Estimated via logistic GLM with heteroskedasticity-consistent (HC3) standard errors on the ${ov.train_rows.toLocaleString()}-row training split, excluding leaked Health_condition and geographic Home_division.`,
              `Diestimasi melalui logistic GLM dengan standard error kokoh heteroskedastisitas (HC3) pada ${ov.train_rows.toLocaleString()} data latih, mengecualikan variabel bocor Health_condition dan geografis Home_division.`,
            )}
          </p>

          <div className="mt-6 grid grid-cols-1 gap-8 border-t border-[var(--border)] pt-6 lg:grid-cols-[1.25fr_0.75fr]">
            <div>
              <h3 className="mb-4 text-[16px] font-semibold text-[var(--text)]">
                {t('HC3 Adjusted Odds Ratios (all 10 predictors)', 'HC3 Adjusted Odds Ratios (10 prediktor)')}
              </h3>
              <OddsRatioForestPlot terms={edaAggregates.adjusted_odds_ratios} />
            </div>

            <div className="border-t border-[var(--border)] pt-5 lg:border-t-0 lg:border-l lg:pt-0 lg:pl-8">
              <h3 className="mb-3 text-[16px] font-semibold text-[var(--text)]">
                {t('Interaction Likelihood-Ratio Tests (Holm-adjusted)', 'Uji Interaksi Likelihood-Ratio (terkoreksi Holm)')}
              </h3>
              <div className="overflow-x-auto">
                <table className="w-full border-collapse text-left text-[13px]">
                  <thead>
                    <tr className="border-b border-[var(--border)] text-[12px] font-semibold text-[var(--text-secondary)]">
                      <th className="py-2 pr-2">{t('Interaction pair', 'Pasangan interaksi')}</th>
                      <th className="py-2 px-2 text-right">LRT</th>
                      <th className="py-2 pl-2 text-right">Holm p</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--border)]/70">
                    {edaAggregates.interaction_lrt.map((row) => (
                      <tr key={row.interaction_pair}>
                        <td className="py-2.5 pr-2 font-medium text-[var(--text)]">
                          {row.interaction_pair.replaceAll('_', ' ')}
                        </td>
                        <td className="py-2.5 px-2 text-right font-mono-num">{row.likelihood_ratio.toFixed(2)}</td>
                        <td className="py-2.5 pl-2 text-right font-mono-num">
                          <span
                            className={
                              row.supported_at_0_05
                                ? 'rounded-[6px] bg-[var(--accent-soft)] px-2 py-0.5 font-semibold text-[var(--accent-on-soft)]'
                                : 'text-[var(--text-muted)]'
                            }
                          >
                            {row.p_value_holm < 0.0001 ? '<0.0001' : row.p_value_holm.toFixed(4)}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="mt-5 border-t border-[var(--border)] pt-4 flex flex-wrap gap-4 text-[14px]">
                <Link
                  to="/explorer"
                  className="inline-flex min-h-[44px] items-center gap-1.5 font-semibold text-[var(--accent)] hover:underline no-underline"
                >
                  {t('Explore all 7 distributions & clusters', 'Jelajahi 7 distribusi & cluster')}
                  <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                </Link>
                <Link
                  to="/lab"
                  className="inline-flex min-h-[44px] items-center gap-1.5 font-semibold text-[var(--accent)] hover:underline no-underline"
                >
                  {t('Try the Screening Lab', 'Coba Lab Simulasi')}
                  <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                </Link>
              </div>
            </div>
          </div>
        </CollapsibleSection>
      </div>
    </div>
  )
}
