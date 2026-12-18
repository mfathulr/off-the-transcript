import { useMemo } from 'react'
import { useSearchParams } from 'react-router-dom'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { CollapsibleSection } from '@/components/CollapsibleSection'
import { useLanguage } from '@/context/LanguageContext'
import { getChartPalette, useTheme } from '@/context/ThemeContext'
import { getPipelineStages } from '@/lib/i18n'
import { edaAggregates, humanizeFeatureName, modelObservatory } from '@/lib/researchData'

type ObsTab = 'benchmarks' | 'explainability' | 'responsible-ai' | 'architecture'

export function ObservatoryPage() {
  const { theme } = useTheme()
  const { lang, t } = useLanguage()
  const palette = getChartPalette(theme)
  const pipelineStages = useMemo(() => getPipelineStages(lang), [lang])

  const [searchParams, setSearchParams] = useSearchParams()
  const rawTab = searchParams.get('tab') as ObsTab | null
  const activeTab: ObsTab =
    rawTab && ['benchmarks', 'explainability', 'responsible-ai', 'architecture'].includes(rawTab)
      ? rawTab
      : 'benchmarks'

  const setTab = (tKey: ObsTab) => setSearchParams({ tab: tKey }, { replace: true })

  const holdout = modelObservatory.holdout_metrics
  const summary = modelObservatory.model_summary
  const overfit = modelObservatory.overfit_root_cause
  const repeatedCv = useMemo(
    () =>
      [...modelObservatory.repeated_cv_comparison]
        .sort((a, b) => a.average_precision - b.average_precision)
        .map((r) => ({
          ...r,
          label: r.model.replace('_original', '').replaceAll('_', ' '),
        })),
    [],
  )

  const learningCurveSeries = useMemo(() => {
    const bySamples = new Map<number, Record<string, number>>()
    for (const pt of modelObservatory.learning_curves) {
      const entry = bySamples.get(pt.train_samples) ?? { train_samples: pt.train_samples }
      if (pt.model === 'random_forest_tuned') {
        entry.rf_train = Number(pt.train_score_mean.toFixed(4))
        entry.rf_val = Number(pt.val_score_mean.toFixed(4))
      } else if (pt.model === 'logistic_original') {
        entry.lr_val = Number(pt.val_score_mean.toFixed(4))
      } else if (pt.model === 'hist_gb_original') {
        entry.hgb_val = Number(pt.val_score_mean.toFixed(4))
      }
      bySamples.set(pt.train_samples, entry)
    }
    return Array.from(bySamples.values()).sort((a, b) => a.train_samples - b.train_samples)
  }, [])

  const shapRows = useMemo(
    () =>
      [...modelObservatory.explainability.treeshap_source_importance]
        .sort((a, b) => a.mean_abs_shap - b.mean_abs_shap)
        .map((r) => ({ ...r, label: humanizeFeatureName(r.feature) })),
    [],
  )

  const permRows = useMemo(
    () =>
      [...modelObservatory.explainability.permutation_importance]
        .sort((a, b) => a.ap_importance_mean - b.ap_importance_mean)
        .map((r) => ({ ...r, label: humanizeFeatureName(r.feature) })),
    [],
  )

  const leakDist = edaAggregates.distributions.find((d) => d.key === 'health_condition_leakage')
  const relFriendAudit = modelObservatory.two_way_oof_audits[0]?.rows ?? []

  const tooltipStyle = {
    backgroundColor: 'var(--chart-tooltip-bg)',
    color: 'var(--chart-tooltip-text)',
    borderColor: 'var(--border)',
    borderRadius: '8px',
    fontSize: '12px',
  }

  return (
    <div className="w-full px-4 py-8 md:px-6 md:py-10 lg:px-8">
      <div className="max-w-[72ch]">
        <p className="text-[13px] font-semibold text-[var(--accent)]">
          {t(
            `Technical Dossier · Model v${modelObservatory.version} · Holdout n=893`,
            `Dossier Teknis · Model v${modelObservatory.version} · Holdout n=893`,
          )}
        </p>
        <h1 className="mt-2 text-[32px] font-bold leading-[1.2] text-[var(--text)] md:text-[38px]">
          {t('Model Observatory & Governance', 'Observatorium Model & Tata Kelola')}
        </h1>
        <p className="mt-3 text-[15px] leading-[1.7] text-[var(--text-secondary)]">
          {t(
            'Full experimental evidence: eight supervised model families, generalization diagnostics, TreeSHAP attributions, documented subgroup blind spots, and reproducible hybrid architecture.',
            'Bukti eksperimental lengkap: delapan keluarga model tersupervisi, diagnostik generalisasi, atribusi TreeSHAP, blind spot subgrup terdokumentasi, serta arsitektur hybrid yang reproducible.',
          )}
        </p>
      </div>

      <dl
        className="mt-8 grid grid-cols-2 gap-4 rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-4 sm:grid-cols-4 md:p-6"
        style={{ boxShadow: 'var(--shadow-sm)' }}
      >
        <div>
          <dt className="text-[12px] font-medium text-[var(--text-muted)]">Holdout ROC-AUC</dt>
          <dd className="mt-1 font-mono-num text-[26px] md:text-[30px] font-bold leading-[1.15] text-[var(--text)]">
            {holdout.roc_auc.toFixed(4)}
          </dd>
          <dd className="mt-0.5 text-[12px] text-[var(--text-muted)]">
            {t('Untouched test split (n=893)', 'Data uji terkunci (n=893)')}
          </dd>
        </div>
        <div>
          <dt className="text-[12px] font-medium text-[var(--text-muted)]">Holdout PR-AUC</dt>
          <dd className="mt-1 font-mono-num text-[26px] md:text-[30px] font-bold leading-[1.15] text-[var(--accent)]">
            {holdout.average_precision.toFixed(4)}
          </dd>
          <dd className="mt-0.5 text-[12px] text-[var(--text-muted)]">
            {t('Primary imbalanced metric', 'Metrik seleksi utama')}
          </dd>
        </div>
        <div>
          <dt className="text-[12px] font-medium text-[var(--text-muted)]">Holdout Brier score</dt>
          <dd className="mt-1 font-mono-num text-[26px] md:text-[30px] font-bold leading-[1.15] text-[var(--text)]">
            {holdout.brier_score.toFixed(4)}
          </dd>
          <dd className="mt-0.5 text-[12px] text-[var(--text-muted)]">
            {t('Selected:', 'Dipilih:')} {summary.selected_calibration}
          </dd>
        </div>
        <div>
          <dt className="text-[12px] font-medium text-[var(--text-muted)]">Ref. recall @ 0.29</dt>
          <dd className="mt-1 font-mono-num text-[26px] md:text-[30px] font-bold leading-[1.15] text-[var(--text)]">
            {(holdout.recall_sensitivity * 100).toFixed(1)}%
          </dd>
          <dd className="mt-0.5 text-[12px] text-[var(--text-muted)]">
            Spec {(holdout.specificity * 100).toFixed(1)}% · Prec {(holdout.precision * 100).toFixed(1)}%
          </dd>
        </div>
      </dl>

      <div
        role="tablist"
        aria-label={t('Technical dossier sections', 'Bagian dossier teknis')}
        className="mt-8 flex flex-nowrap overflow-x-auto gap-1 border-b border-[var(--border)]"
      >
        {(
          [
            ['benchmarks', t('Benchmarks & Generalization', 'Benchmark & Generalisasi')],
            ['explainability', t('Explainability & Thresholds', 'Explainability & Threshold')],
            ['responsible-ai', t('Responsible AI & Blind Spots', 'Etika AI & Blind Spot')],
            ['architecture', t('Pipeline & Architecture', 'Pipeline & Arsitektur')],
          ] as const
        ).map(([key, label]) => (
          <button
            key={key}
            role="tab"
            type="button"
            aria-selected={activeTab === key}
            onClick={() => setTab(key)}
            className={[
              'relative min-h-[44px] shrink-0 whitespace-nowrap px-4 py-2.5 text-[14px] font-medium transition-colors duration-150',
              activeTab === key
                ? 'text-[var(--accent)] font-semibold after:absolute after:bottom-[-1px] after:left-0 after:right-0 after:h-[2px] after:bg-[var(--accent)]'
                : 'text-[var(--text-secondary)] hover:text-[var(--text)]',
            ].join(' ')}
          >
            {label}
          </button>
        ))}
      </div>

      {activeTab === 'benchmarks' ? (
        <div className="mt-6 space-y-5">
          <CollapsibleSection
            id="obs-cv-curves"
            eyebrow={t('Repeated Stratified CV & Overfitting Analysis', 'Repeated Stratified CV & Analisis Overfitting')}
            title={t('Model Family Benchmarks & Learning Curves', 'Benchmark Keluarga Model & Learning Curve')}
            summary={t(
              '8 supervised families across 15 splits alongside sample-size learning curves and repeated socio-demographic profiles.',
              '8 keluarga model tersupervisi pada 15 split beserta learning curve dan profil sosio-demografis berulang.',
            )}
            badge={t('8 families · 15 splits', '8 model · 15 split')}
            defaultOpen
          >
            <div className="grid grid-cols-1 gap-8 lg:grid-cols-2">
              <div>
                <h3 className="text-[18px] font-semibold text-[var(--text)]">Repeated Stratified CV</h3>
                <p className="mt-1 text-[14px] text-[var(--text-secondary)]">
                  {t(
                    'Ranked by PR-AUC (primary imbalanced selection metric). Random Forest leads both CV PR-AUC (0.5104) and ROC-AUC (0.7512).',
                    'Diurutkan berdasarkan PR-AUC (metrik seleksi kelas tidak seimbang). Random Forest unggul pada CV PR-AUC (0,5104) dan ROC-AUC (0,7512).',
                  )}
                </p>
                <div className="mt-4">
                  <ResponsiveContainer width="100%" height={290}>
                    <BarChart data={repeatedCv} layout="vertical" margin={{ top: 4, right: 20, left: 6, bottom: 4 }}>
                      <CartesianGrid horizontal={false} stroke={palette.grid} strokeDasharray="3 3" />
                      <XAxis type="number" domain={[0, 0.85]} tick={{ fontSize: 11, fill: palette.axis }} />
                      <YAxis type="category" dataKey="label" width={118} tick={{ fontSize: 12, fill: palette.text }} />
                      <Tooltip cursor={{ fill: palette.cursorFill }} contentStyle={tooltipStyle} />
                      <Legend wrapperStyle={{ fontSize: 12, color: palette.text }} />
                      <Bar
                        dataKey="average_precision"
                        name="PR-AUC"
                        fill={palette.primary}
                        radius={[0, 3, 3, 0]}
                        barSize={10}
                        isAnimationActive={false}
                      />
                      <Bar
                        dataKey="roc_auc"
                        name="ROC-AUC"
                        fill={palette.fourth}
                        radius={[0, 3, 3, 0]}
                        barSize={10}
                        isAnimationActive={false}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="border-t border-[var(--border)] pt-6 lg:border-t-0 lg:border-l lg:pt-0 lg:pl-8">
                <h3 className="text-[18px] font-semibold text-[var(--text)]">
                  {t('Learning Curves & Overfitting Diagnosis', 'Learning Curve & Diagnosis Overfitting')}
                </h3>
                <p className="mt-1 text-[14px] text-[var(--text-secondary)]">
                  {t(
                    'Validation PR-AUC plateaus near ~0.50 across tree models while training score stays higher, explained by ',
                    'PR-AUC validasi melandai di kisaran ~0,50 di seluruh model pohon sementara skor latih lebih tinggi, dijelaskan oleh ',
                  )}
                  <strong className="text-[var(--text)]">
                    {overfit.mixed_label_strata_count} / {overfit.repeated_strata_count} (45.5%)
                  </strong>{' '}
                  {t(
                    'repeated socio-demographic profiles carrying both Yes and No outcomes.',
                    'profil sosio-demografis identik yang memuat label Yes dan No sekaligus.',
                  )}
                </p>
                <div className="mt-4">
                  <ResponsiveContainer width="100%" height={300}>
                    <LineChart data={learningCurveSeries} margin={{ top: 8, right: 16, left: 0, bottom: 16 }}>
                      <CartesianGrid stroke={palette.grid} strokeDasharray="3 3" />
                      <XAxis
                        dataKey="train_samples"
                        tick={{ fontSize: 11, fill: palette.axis, fontFamily: 'JetBrains Mono' }}
                        label={{
                          value: t('Training samples', 'Jumlah sampel latih'),
                          position: 'insideBottom',
                          offset: -8,
                          fontSize: 11,
                          fill: palette.axis,
                        }}
                      />
                      <YAxis
                        domain={[0.4, 1.0]}
                        ticks={[0.4, 0.55, 0.7, 0.85, 1.0]}
                        tick={{ fontSize: 11, fill: palette.axis, fontFamily: 'JetBrains Mono' }}
                      />
                      <Tooltip contentStyle={tooltipStyle} />
                      <Legend wrapperStyle={{ fontSize: 12, paddingTop: '10px' }} />
                      <Line
                        type="monotone"
                        dataKey="rf_train"
                        name="RF Tuned Train PR-AUC"
                        stroke={palette.semantic.elevated}
                        strokeDasharray="5 4"
                        strokeWidth={2}
                        isAnimationActive={false}
                      />
                      <Line
                        type="monotone"
                        dataKey="rf_val"
                        name="RF Tuned Val PR-AUC"
                        stroke={palette.primary}
                        strokeWidth={2.5}
                        isAnimationActive={false}
                      />
                      <Line
                        type="monotone"
                        dataKey="hgb_val"
                        name="HistGB Val PR-AUC"
                        stroke={palette.fourth}
                        strokeWidth={1.8}
                        isAnimationActive={false}
                      />
                      <Line
                        type="monotone"
                        dataKey="lr_val"
                        name="Logistic Val PR-AUC"
                        stroke={palette.secondary}
                        strokeWidth={1.8}
                        isAnimationActive={false}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          </CollapsibleSection>

          <CollapsibleSection
            id="obs-nested-cv"
            eyebrow={t('Outer-Fold Generalization', 'Generalisasi Outer-Fold')}
            title={t('5×3 Nested Cross-Validation Summary', 'Ringkasan 5×3 Nested Cross-Validation')}
            summary={t(
              'Inspect nested out-of-sample PR-AUC, standard deviation, ROC-AUC, and Brier scores for all 8 families.',
              'Tinjau skor out-of-sample nested PR-AUC, standar deviasi, ROC-AUC, dan Brier score untuk ke-8 model.',
            )}
            badge={t('8 model families', '8 model')}
            defaultOpen={false}
          >
            <div className="overflow-x-auto">
              <table className="w-full min-w-[540px] border-collapse text-left text-[13px]">
                <thead>
                  <tr className="border-b border-[var(--border)] bg-[var(--surface-subtle)] text-[12px] font-semibold text-[var(--text)]">
                    <th className="px-3 py-2.5">{t('Model family', 'Keluarga model')}</th>
                    <th className="px-3 py-2.5 text-right">Nested PR-AUC</th>
                    <th className="px-3 py-2.5 text-right">± Std</th>
                    <th className="px-3 py-2.5 text-right">Nested ROC-AUC</th>
                    <th className="px-3 py-2.5 text-right">Brier score</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border)]/70">
                  {modelObservatory.nested_cv_comparison.map((row) => (
                    <tr
                      key={row.model}
                      className={row.model === summary.selected_family ? 'bg-[var(--accent-soft)]/50 font-semibold' : ''}
                    >
                      <td className="px-3 py-2 text-[var(--text)]">{row.model.replaceAll('_', ' ')}</td>
                      <td className="px-3 py-2 text-right font-mono-num">{row.average_precision.toFixed(4)}</td>
                      <td className="px-3 py-2 text-right font-mono-num text-[var(--text-secondary)]">
                        {row.average_precision_std.toFixed(4)}
                      </td>
                      <td className="px-3 py-2 text-right font-mono-num">{row.roc_auc.toFixed(4)}</td>
                      <td className="px-3 py-2 text-right font-mono-num">{row.brier_score.toFixed(4)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CollapsibleSection>
        </div>
      ) : null}

      {activeTab === 'explainability' ? (
        <div className="mt-6 space-y-5">
          <CollapsibleSection
            id="obs-importance"
            eyebrow={t('Global Feature Attribution', 'Atribusi Fitur Global')}
            title={t('TreeSHAP & Permutation Importance', 'TreeSHAP & Permutation Importance')}
            summary={t(
              'Source-predictor attribution rankings aggregated across encoded columns and PR-AUC perturbation drops.',
              'Peringkat atribusi prediktor sumber diagregasikan dari kolom one-hot serta penurunan PR-AUC permutasi.',
            )}
            badge="n=1,000 SHAP"
            defaultOpen
          >
            <div className="grid grid-cols-1 gap-8 lg:grid-cols-2">
              <div>
                <h3 className="text-[18px] font-semibold text-[var(--text)]">
                  {t('TreeSHAP Importance (n=1,000 train sample)', 'TreeSHAP Importance (n=1.000 sampel latih)')}
                </h3>
                <p className="mt-1 text-[14px] text-[var(--text-secondary)]">
                  {t(
                    'Mean absolute SHAP value aggregated back to each source predictor.',
                    'Rata-rata nilai absolut SHAP yang diagregasikan kembali ke masing-masing prediktor asal.',
                  )}
                </p>
                <div className="mt-4">
                  <ResponsiveContainer width="100%" height={300}>
                    <BarChart data={shapRows} layout="vertical" margin={{ top: 4, right: 24, left: 6, bottom: 4 }}>
                      <CartesianGrid horizontal={false} stroke={palette.grid} strokeDasharray="3 3" />
                      <XAxis type="number" tick={{ fontSize: 11, fill: palette.axis, fontFamily: 'JetBrains Mono' }} />
                      <YAxis type="category" dataKey="label" width={155} tick={{ fontSize: 12, fill: palette.text }} />
                      <Tooltip cursor={{ fill: palette.cursorFill }} contentStyle={tooltipStyle} />
                      <Bar
                        dataKey="mean_abs_shap"
                        name="Mean |SHAP|"
                        fill={palette.primary}
                        radius={[0, 4, 4, 0]}
                        barSize={18}
                        isAnimationActive={false}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="border-t border-[var(--border)] pt-6 lg:border-t-0 lg:border-l lg:pt-0 lg:pl-8">
                <h3 className="text-[18px] font-semibold text-[var(--text)]">
                  {t('Permutation Importance (PR-AUC drop)', 'Permutation Importance (penurunan PR-AUC)')}
                </h3>
                <p className="mt-1 text-[14px] text-[var(--text-secondary)]">
                  {t(
                    'Drop in Average Precision when each predictor is randomly permuted.',
                    'Penurunan Average Precision saat nilai prediktor diacak.',
                  )}
                </p>
                <div className="mt-4">
                  <ResponsiveContainer width="100%" height={300}>
                    <BarChart data={permRows} layout="vertical" margin={{ top: 4, right: 24, left: 6, bottom: 4 }}>
                      <CartesianGrid horizontal={false} stroke={palette.grid} strokeDasharray="3 3" />
                      <XAxis type="number" tick={{ fontSize: 11, fill: palette.axis, fontFamily: 'JetBrains Mono' }} />
                      <YAxis type="category" dataKey="label" width={155} tick={{ fontSize: 12, fill: palette.text }} />
                      <Tooltip cursor={{ fill: palette.cursorFill }} contentStyle={tooltipStyle} />
                      <Bar
                        dataKey="ap_importance_mean"
                        name="PR-AUC drop"
                        fill={palette.secondary}
                        radius={[0, 4, 4, 0]}
                        barSize={18}
                        isAnimationActive={false}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          </CollapsibleSection>

          <CollapsibleSection
            id="obs-bands-thresholds"
            eyebrow={t('Score Policy & Cutoff Audit', 'Kebijakan Skor & Audit Cutoff')}
            title={t('Three-Zone Holdout Bands & OOF Reference Cutoffs', 'Zona Skor 3-Band (Holdout) & Cutoff Referensi OOF')}
            summary={t(
              'Empirical Depression=Yes prevalence across Lower (<0.20), Gray (0.20–<0.35), and Elevated (>=0.35) zones.',
              'Prevalensi empiris Depression=Yes pada zona Rendah (<0,20), Abu-abu (0,20–<0,35), dan Tinggi (>=0,35).',
            )}
            badge="Holdout n=893"
            defaultOpen={false}
          >
            <div className="grid grid-cols-1 gap-8 lg:grid-cols-2">
              <div className="overflow-x-auto">
                <h3 className="mb-3 text-[16px] font-semibold text-[var(--text)]">
                  {t('Holdout Three-Zone Score Bands (n=893)', 'Zona Skor 3-Band pada Holdout (n=893)')}
                </h3>
                <table className="w-full border-collapse text-left text-[13px]">
                  <thead>
                    <tr className="border-b border-[var(--border)] bg-[var(--surface-subtle)] text-[12px] font-semibold text-[var(--text)]">
                      <th className="px-3 py-2.5">{t('Score band', 'Zona skor')}</th>
                      <th className="px-3 py-2.5 text-right">{t('n (share)', 'n (porsi)')}</th>
                      <th className="px-3 py-2.5 text-right">{t('Observed Yes', 'Yes tercatat')}</th>
                      <th className="px-3 py-2.5 text-right">{t('Mean score', 'Rata-rata skor')}</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--border)]/70">
                    {modelObservatory.risk_bands.holdout.map((b) => (
                      <tr key={b.band_key}>
                        <td className="px-3 py-2 font-medium text-[var(--text)]">{b.risk_band}</td>
                        <td className="px-3 py-2 text-right font-mono-num">
                          {b.n} ({b.share_percent.toFixed(1)}%)
                        </td>
                        <td className="px-3 py-2 text-right font-mono-num font-semibold text-[var(--accent)]">
                          {b.observed_yes_percent.toFixed(1)}%
                        </td>
                        <td className="px-3 py-2 text-right font-mono-num text-[var(--text-secondary)]">
                          {b.mean_predicted_percent.toFixed(1)}%
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div className="overflow-x-auto border-t border-[var(--border)] pt-6 lg:border-t-0 lg:border-l lg:pt-0 lg:pl-8">
                <h3 className="mb-3 text-[16px] font-semibold text-[var(--text)]">
                  {t('OOF Reference Threshold Comparison (n=3,571)', 'Perbandingan Cutoff Referensi OOF (n=3.571)')}
                </h3>
                <table className="w-full border-collapse text-left text-[13px]">
                  <thead>
                    <tr className="border-b border-[var(--border)] bg-[var(--surface-subtle)] text-[12px] font-semibold text-[var(--text)]">
                      <th className="px-3 py-2.5">Cutoff</th>
                      <th className="px-3 py-2.5 text-right">Recall</th>
                      <th className="px-3 py-2.5 text-right">Specificity</th>
                      <th className="px-3 py-2.5 text-right">Precision</th>
                      <th className="px-3 py-2.5 text-right">F1</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--border)]/70">
                    {modelObservatory.oof_threshold_comparison.map((tRow) => (
                      <tr key={tRow.model}>
                        <td className="px-3 py-2 font-medium text-[var(--text)]">{tRow.model}</td>
                        <td className="px-3 py-2 text-right font-mono-num">{(tRow.recall_sensitivity * 100).toFixed(1)}%</td>
                        <td className="px-3 py-2 text-right font-mono-num">{(tRow.specificity * 100).toFixed(1)}%</td>
                        <td className="px-3 py-2 text-right font-mono-num">{(tRow.precision * 100).toFixed(1)}%</td>
                        <td className="px-3 py-2 text-right font-mono-num">{tRow.f1.toFixed(3)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </CollapsibleSection>
        </div>
      ) : null}

      {activeTab === 'responsible-ai' ? (
        <div className="mt-6 space-y-5">
          <CollapsibleSection
            id="obs-leakage-privacy"
            eyebrow={t('Data Governance & Scope', 'Tata Kelola Data & Batasan')}
            title={t('Target Leakage Exclusion & Zero-Persistence Boundaries', 'Pencegahan Target Leakage & Privasi Nol-Penyimpanan')}
            summary={t(
              'Documents why Health_condition and Home_division were excluded and strict non-clinical safeguards.',
              'Mendokumentasikan alasan pengecualian Health_condition & Home_division serta batas penggunaan non-klinis.',
            )}
            badge={t('2 excluded columns', '2 kolom dikecualikan')}
            defaultOpen
          >
            <div className="grid grid-cols-1 gap-8 md:grid-cols-2">
              <div className="rounded-[10px] border border-[var(--warning)]/35 bg-[var(--warning-soft)] p-5">
                <h3 className="text-[18px] font-semibold text-[var(--warning)]">
                  {t('Target Leakage Prevention', 'Pencegahan Target Leakage')}
                </h3>
                <p className="mt-2 text-[14px] leading-relaxed text-[var(--warning)]">
                  {t(
                    'Raw survey column Health_condition was audited and excluded before modeling because its categories map deterministically to the label (causing an illusory 0.999 CV ROC-AUC). Home_division was also excluded for geographic portability.',
                    'Kolom survei Health_condition diaudit dan dikecualikan sebelum pemodelan karena kategorinya memetakan target secara deterministik (memicu ilusi 0,999 CV ROC-AUC). Home_division juga dilepas demi portabilitas geografis.',
                  )}
                </p>
                {leakDist ? (
                  <dl className="mt-4 grid grid-cols-2 gap-x-4 gap-y-2 border-t border-[var(--warning)]/25 pt-3 text-[12px]">
                    {leakDist.points.map((p) => (
                      <div key={p.label} className="flex items-baseline justify-between gap-2">
                        <dt className="font-semibold text-[var(--warning)]">{p.label}</dt>
                        <dd className="font-mono-num text-[var(--warning)]">
                          {p.yes_rate_percent.toFixed(1)}% ({p.yes_count}/{p.count})
                        </dd>
                      </div>
                    ))}
                  </dl>
                ) : null}
              </div>

              <div className="border-t border-[var(--border)] pt-5 md:border-t-0 md:border-l md:pt-0 md:pl-8">
                <h3 className="text-[18px] font-semibold text-[var(--text)]">
                  {t('Zero-Persistence Privacy & Non-Clinical Boundaries', 'Privasi Tanpa Penyimpanan & Batas Non-Klinis')}
                </h3>
                <ul className="mt-3 space-y-2.5 text-[14px] leading-relaxed text-[var(--text-secondary)] list-disc pl-5">
                  <li>
                    <strong className="text-[var(--text)]">{t('Not clinical triage:', 'Bukan triase klinis:')}</strong>{' '}
                    {t(
                      'Lower (<0.20) is never labeled safe (9.8% holdout Yes rate), and Elevated (>=0.35) is never a depression diagnosis.',
                      'Zona Rendah (<0,20) tidak pernah disebut aman (9,8% kasus Yes pada holdout), dan Tinggi (>=0,35) bukan diagnosis depresi.',
                    )}
                  </li>
                  <li>
                    <strong className="text-[var(--text)]">{t('Uncalibrated scores:', 'Skor belum terkalibrasi:')}</strong>{' '}
                    {t(
                      'Outputs are native Random Forest estimates paired with holdout event rates, not clinically calibrated individual risk probabilities.',
                      'Keluaran adalah estimasi asli Random Forest yang dipasangkan dengan kejadian holdout, bukan probabilitas klinis individual terkalibrasi.',
                    )}
                  </li>
                  <li>
                    <strong className="text-[var(--text)]">{t('Zero storage:', 'Nol penyimpanan:')}</strong>{' '}
                    {t(
                      'Screening inputs and optional PDF header labels remain strictly in ephemeral session memory.',
                      'Input simulasi dan label PDF opsional hanya berada di memori sesi browser sementara.',
                    )}
                  </li>
                </ul>
              </div>
            </div>
          </CollapsibleSection>

          <CollapsibleSection
            id="obs-subgroup-1way"
            eyebrow={t('Fairness & Reliability Audit', 'Audit Fairness & Reliabilitas')}
            title={t(
              'Holdout 1-Way Subgroup Sensitivity Audit (@ 0.29 Reference Threshold)',
              'Audit Sensitivitas Subgrup 1-Arah pada Holdout (@ Cutoff Referensi 0,29)',
            )}
            summary={t(
              'Highlights the 6.1% recall blind spot in In a Relationship students (2/33 positives detected).',
              'Menyoroti blind spot recall 6,1% pada mahasiswa Menjalin Hubungan (hanya 2 dari 33 kasus positif terdeteksi).',
            )}
            badge={t('6.1% recall blind spot', 'Blind spot recall 6,1%')}
            badgeVariant="status"
            defaultOpen
          >
            <div className="overflow-x-auto">
              <table className="w-full min-w-[600px] border-collapse text-left text-[13px]">
                <thead>
                  <tr className="border-b border-[var(--border)] bg-[var(--surface-subtle)] text-[12px] font-semibold text-[var(--text)]">
                    <th className="px-3 py-2.5">{t('Feature', 'Fitur')}</th>
                    <th className="px-3 py-2.5">{t('Subgroup', 'Subgrup')}</th>
                    <th className="px-3 py-2.5 text-right">n</th>
                    <th className="px-3 py-2.5 text-right">{t('Positives', 'Positif')}</th>
                    <th className="px-3 py-2.5 text-right">Recall</th>
                    <th className="px-3 py-2.5 text-right">Specificity</th>
                    <th className="px-3 py-2.5 text-right">{t('Missed (FN)', 'Terlewat (FN)')}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border)]/70">
                  {modelObservatory.subgroup_audits.map((row) => {
                    const lowRecall = row.sensitivity_recall < 0.25 && row.positive_n >= 10
                    return (
                      <tr key={`${row.group_feature}-${row.group}`} className={lowRecall ? 'bg-[var(--danger-soft)]' : ''}>
                        <td className="px-3 py-2 text-[var(--text-secondary)]">{humanizeFeatureName(row.group_feature)}</td>
                        <td className="px-3 py-2 font-medium text-[var(--text)]">{row.group}</td>
                        <td className="px-3 py-2 text-right font-mono-num">{row.n}</td>
                        <td className="px-3 py-2 text-right font-mono-num">{row.positive_n}</td>
                        <td
                          className={`px-3 py-2 text-right font-mono-num font-semibold ${
                            lowRecall ? 'text-[var(--danger)]' : ''
                          }`}
                        >
                          {(row.sensitivity_recall * 100).toFixed(1)}%
                        </td>
                        <td className="px-3 py-2 text-right font-mono-num">{(row.specificity * 100).toFixed(1)}%</td>
                        <td className="px-3 py-2 text-right font-mono-num">{row.false_negative}</td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          </CollapsibleSection>

          {relFriendAudit.length > 0 ? (
            <CollapsibleSection
              id="obs-subgroup-2way"
              eyebrow={t('Intersection Audit (OOF n=3,571)', 'Audit Irisan Subgrup (OOF n=3.571)')}
              title={t(
                'Two-Way OOF Sensitivity Blind Spot (Relationship × Friend Circle)',
                'Blind Spot Sensitivitas OOF 2-Arah (Status Hubungan × Lingkar Teman)',
              )}
              summary={t(
                'Joint subgroup breakdown revealing 0.0% OOF recall in smaller positive relationship strata.',
                'Rincian subgrup gabungan yang mengungkap 0,0% OOF recall di strata positif berukuran kecil.',
              )}
              badge={t('Joint strata audit', 'Audit strata gabungan')}
              defaultOpen={false}
            >
              <div className="overflow-x-auto">
                <table className="w-full min-w-[540px] border-collapse text-left text-[13px]">
                  <thead>
                    <tr className="border-b border-[var(--border)] bg-[var(--surface-subtle)] text-[12px] font-semibold text-[var(--text)]">
                      <th className="px-3 py-2.5">{t('Joint subgroup', 'Subgrup gabungan')}</th>
                      <th className="px-3 py-2.5 text-right">n</th>
                      <th className="px-3 py-2.5 text-right">{t('Positive n', 'Positif n')}</th>
                      <th className="px-3 py-2.5 text-right">OOF Recall</th>
                      <th className="px-3 py-2.5 text-right">{t('False Negatives', 'False Negative')}</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--border)]/70">
                    {relFriendAudit.map((r) => (
                      <tr key={r.group} className={r.sensitivity_recall === 0 ? 'bg-[var(--danger-soft)]' : ''}>
                        <td className="px-3 py-2 font-medium text-[var(--text)]">{r.group}</td>
                        <td className="px-3 py-2 text-right font-mono-num">{r.n}</td>
                        <td className="px-3 py-2 text-right font-mono-num">{r.positive_n}</td>
                        <td
                          className={`px-3 py-2 text-right font-mono-num font-semibold ${
                            r.sensitivity_recall === 0 ? 'text-[var(--danger)]' : ''
                          }`}
                        >
                          {(r.sensitivity_recall * 100).toFixed(1)}%
                        </td>
                        <td className="px-3 py-2 text-right font-mono-num">{r.false_negative}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </CollapsibleSection>
          ) : null}
        </div>
      ) : null}

      {activeTab === 'architecture' ? (
        <div className="mt-6 space-y-5">
          <CollapsibleSection
            id="obs-pipeline"
            eyebrow={t('End-to-End Methodology', 'Metodologi End-to-End')}
            title={t('Reproducible Research Pipeline (Notebooks 00 to 05)', 'Pipeline Riset Reproducible (Notebook 00 hingga 05)')}
            summary={t(
              'Strict split isolation separating train-only exploration from the locked 893-row holdout cohort.',
              'Isolasi split ketat yang memisahkan eksplorasi train-only dari 893 baris data uji holdout.',
            )}
            badge={t('7 stages', '7 tahap')}
            defaultOpen
          >
            <ol className="grid grid-cols-1 gap-3.5 sm:grid-cols-2 lg:grid-cols-4 list-none p-0 m-0">
              {pipelineStages.map((stage) => (
                <li
                  key={stage.step}
                  className="rounded-[10px] bg-[var(--surface-subtle)] p-4 flex flex-col gap-1.5"
                >
                  <span className="inline-block w-fit rounded-[6px] bg-[var(--brand-primary)] px-2 py-0.5 font-mono-num text-[11px] font-semibold text-[var(--on-primary)]">
                    {stage.step}
                  </span>
                  <div className="text-[14px] font-semibold text-[var(--text)]">{stage.title}</div>
                  <p className="text-[13px] leading-relaxed text-[var(--text-secondary)]">{stage.detail}</p>
                </li>
              ))}
            </ol>
          </CollapsibleSection>

          <CollapsibleSection
            id="obs-hybrid-provenance"
            eyebrow={t('Deployment & Artifact Integrity', 'Arsitektur Deployment & Integritas Artefak')}
            title={t('Hybrid Cloud Showcase Architecture & Verified Provenance', 'Arsitektur Hybrid Cloud & Provenansi Artefak')}
            summary={t(
              'Cloudflare Pages + Render Free split architecture and SHA-256 verified repository artifact paths.',
              'Pemisahan delivery statis Cloudflare Pages + layanan FastAPI Render Free serta daftar artefak terverifikasi SHA-256.',
            )}
            badge="Cloudflare + Render"
            defaultOpen={false}
          >
            <div className="grid grid-cols-1 gap-8 lg:grid-cols-2">
              <div>
                <h3 className="text-[18px] font-semibold text-[var(--text)]">
                  {t('Hybrid Cloud Showcase Architecture', 'Arsitektur Hybrid Cloud Showcase')}
                </h3>
                <p className="mt-1 text-[14px] text-[var(--text-secondary)]">
                  {t(
                    'Decouples zero-latency research storytelling from on-demand ML inference for free-tier sustainability.',
                    'Memisahkan narasi riset instan tanpa latensi dari inferensi ML on-demand agar hemat resource di free tier.',
                  )}
                </p>
                <div className="mt-4 space-y-3 text-[13px]">
                  <div className="rounded-[8px] border border-[var(--accent)]/35 bg-[var(--accent-soft)] p-3.5">
                    <div className="font-semibold text-[var(--accent-on-soft)]">
                      1. Cloudflare Pages (Static React + Vite)
                    </div>
                    <p className="mt-1 text-[var(--text-secondary)]">
                      {t(
                        'Bundles verified aggregate JSON exports (~70 KB), self-hosted fonts, interactive charts, and client-side jsPDF export. Instant 24/7 global edge delivery with zero cold starts.',
                        'Membundel ekspor JSON agregat (~70 KB), font self-hosted, grafik interaktif, dan ekspor jsPDF lokal. Tersedia 24/7 di edge tanpa cold start.',
                      )}
                    </p>
                  </div>
                  <div className="rounded-[8px] bg-[var(--surface-subtle)] p-3.5">
                    <div className="font-semibold text-[var(--text)]">2. Render Free FastAPI ML Service (On-Demand)</div>
                    <p className="mt-1 text-[var(--text-secondary)]">
                      {t(
                        'Serves stateless POST /api/demo/inference over models/frozen_rf_pipeline.joblib + deterministic BDT currency conversion, woken cleanly via the Screening Lab Connect button.',
                        'Melayani endpoint stateless POST /api/demo/inference menggunakan models/frozen_rf_pipeline.joblib + konversi mata uang BDT, dinyalakan lewat tombol Sambungkan Mesin ML.',
                      )}
                    </p>
                  </div>
                </div>
              </div>

              <div className="border-t border-[var(--border)] pt-6 lg:border-t-0 lg:border-l lg:pt-0 lg:pl-8">
                <h3 className="text-[18px] font-semibold text-[var(--text)]">
                  {t('Verified Artifact Provenance', 'Sumber Artefak Terverifikasi')}
                </h3>
                <ul className="mt-3 divide-y divide-[var(--border)] text-[13px]">
                  <li className="py-2.5">
                    <div className="font-mono-num font-semibold text-[var(--text)]">
                      models/frozen_rf_pipeline.joblib
                    </div>
                    <div className="text-[var(--text-secondary)]">
                      {t('Frozen Random Forest preprocessing + 200-tree estimator', 'Pipeline preprocessing + estimator 200 pohon Random Forest')}
                    </div>
                  </li>
                  <li className="py-2.5">
                    <div className="font-mono-num font-semibold text-[var(--text)]">
                      app/backend/data/eda_aggregates.json
                    </div>
                    <div className="text-[var(--text-secondary)]">
                      {t('Univariate CIs, 2-way interactions, HC3 ORs & Holm LRTs', 'CI univariat, interaksi 2-arah, OR HC3 & Holm LRT')}
                    </div>
                  </li>
                  <li className="py-2.5">
                    <div className="font-mono-num font-semibold text-[var(--text)]">
                      app/backend/data/model_observatory.json
                    </div>
                    <div className="text-[var(--text-secondary)]">
                      {t('CV benchmarks, learning curves, TreeSHAP & fairness audits', 'Benchmark CV, learning curve, TreeSHAP & audit fairness')}
                    </div>
                  </li>
                  <li className="py-2.5">
                    <div className="font-mono-num font-semibold text-[var(--text)]">
                      data/processed/student_depression_split_manifest.json
                    </div>
                    <div className="text-[var(--text-secondary)]">
                      {t('Deterministic 80/20 stratified split & SHA-256 dataset lock', 'Split terstratifikasi 80/20 deterministik & kunci SHA-256')}
                    </div>
                  </li>
                </ul>
              </div>
            </div>
          </CollapsibleSection>
        </div>
      ) : null}
    </div>
  )
}
