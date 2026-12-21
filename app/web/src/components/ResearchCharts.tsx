import { useMemo, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  LabelList,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { useLanguage } from '@/context/LanguageContext'
import { getChartPalette, useTheme } from '@/context/ThemeContext'
import { humanizeFamilyName, humanizeFeatureName, observatory, type EdaCountRow } from '@/lib/researchData'

function useTooltipStyle() {
  return {
    backgroundColor: 'var(--chart-tooltip-bg)',
    color: 'var(--chart-tooltip-text)',
    borderColor: 'var(--border)',
    borderRadius: '8px',
    fontSize: '12px',
  }
}

export function StatisticalAssociationChart({
  title,
  subtitle,
  rows,
}: {
  title: string
  subtitle: string
  rows: EdaCountRow[]
}) {
  const { theme } = useTheme()
  const { t } = useLanguage()
  const palette = getChartPalette(theme)
  const tooltipStyle = useTooltipStyle()

  const data = useMemo(
    () =>
      [...rows]
        .sort((a, b) => b.yes_rate_percent - a.yes_rate_percent)
        .map((r) => ({
          label: `${r.row} · ${r.col} (n=${r.n.toLocaleString()})`,
          rate: r.yes_rate_percent,
          yes_n: r.yes_n,
          n: r.n,
          wilson: r.wilson_95_percent,
        })),
    [rows],
  )

  return (
    <div className="rounded-[12px] border border-[var(--border)] bg-[var(--surface)] p-4 md:p-5">
      <div className="mb-3">
        <h3 className="text-[16px] font-semibold text-[var(--text)]">{title}</h3>
        <p className="mt-1 text-[13px] text-[var(--text-muted)]">{subtitle}</p>
      </div>
      <div className="h-[250px] w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} layout="vertical" margin={{ top: 6, right: 56, left: 10, bottom: 6 }}>
            <CartesianGrid strokeDasharray="3 3" stroke={palette.grid} horizontal={false} />
            <XAxis
              type="number"
              domain={[0, 55]}
              tick={{ fill: palette.axis, fontSize: 12 }}
              unit="%"
            />
            <YAxis
              type="category"
              dataKey="label"
              width={215}
              tick={{ fill: palette.axis, fontSize: 12 }}
            />
            <Tooltip
              contentStyle={tooltipStyle}
              formatter={(value: number, _name, item) => [
                `${value.toFixed(1)}% (${item.payload.yes_n}/${item.payload.n}, 95% Wilson CI: ${item.payload.wilson}%)`,
                t('Recorded Depression Rate', 'Prevalensi Depresi Tercatat'),
              ]}
            />
            <Bar dataKey="rate" radius={[0, 6, 6, 0]} maxBarSize={26}>
              {data.map((entry, idx) => (
                <Cell
                  key={entry.label}
                  fill={idx === 0 ? palette.semantic.elevated : idx === data.length - 1 ? palette.secondary : palette.primary}
                />
              ))}
              <LabelList
                dataKey="rate"
                position="right"
                formatter={(v: number) => `${v.toFixed(1)}%`}
                style={{ fill: palette.axis, fontSize: 12, fontWeight: 600 }}
              />
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}

export function ModelDiscriminationChart() {
  const { theme } = useTheme()
  const { t } = useLanguage()
  const palette = getChartPalette(theme)
  const tooltipStyle = useTooltipStyle()

  const data = useMemo(() => {
    const complete = observatory.repeated_nested_cv.complete_procedure
    const rows = observatory.repeated_nested_cv.candidates.map((c) => ({
      name: humanizeFamilyName(c.family),
      ap: Number(c.mean_across_repeats.average_precision.toFixed(3)),
      roc: Number(c.mean_across_repeats.roc_auc.toFixed(3)),
      brier: Number(c.mean_across_repeats.brier_score.toFixed(4)),
      sd: Number(c.outer_fold_ap_sd.toFixed(3)),
      isComplete: false,
    }))
    rows.push({
      name: t('Complete Selection Procedure', 'Prosedur Seleksi Lengkap'),
      ap: Number(complete.mean_across_repeats.average_precision.toFixed(3)),
      roc: Number(complete.mean_across_repeats.roc_auc.toFixed(3)),
      brier: Number(complete.mean_across_repeats.brier_score.toFixed(4)),
      sd: Number(complete.outer_fold_ap_sd.toFixed(3)),
      isComplete: true,
    })
    return rows.sort((a, b) => a.ap - b.ap)
  }, [t])

  return (
    <div className="h-[320px] w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ top: 8, right: 64, left: 10, bottom: 8 }}>
          <CartesianGrid strokeDasharray="3 3" stroke={palette.grid} horizontal={false} />
          <XAxis type="number" domain={[0, 0.85]} tick={{ fill: palette.axis, fontSize: 12 }} />
          <YAxis
            type="category"
            dataKey="name"
            width={195}
            tick={{ fill: palette.axis, fontSize: 12 }}
          />
          <Tooltip
            contentStyle={tooltipStyle}
            formatter={(value: number, name: string) => [value.toFixed(3), name]}
          />
          <Legend wrapperStyle={{ fontSize: '12px' }} />
          <Bar
            dataKey="ap"
            name={t('Average Precision (PR-AUC)', 'Average Precision (PR-AUC)')}
            fill={palette.primary}
            radius={[0, 6, 6, 0]}
            maxBarSize={16}
          />
          <Bar
            dataKey="roc"
            name="ROC-AUC"
            fill={palette.secondary}
            radius={[0, 6, 6, 0]}
            maxBarSize={16}
          />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

export function LearningCurveChart() {
  const { theme } = useTheme()
  const { t } = useLanguage()
  const palette = getChartPalette(theme)
  const tooltipStyle = useTooltipStyle()

  const data = useMemo(
    () =>
      observatory.learning_curve.rows.map((r) => ({
        train_n: r.n_train,
        train_ap: Number(r.train_ap.toFixed(3)),
        validation_ap: Number(r.validation_ap.toFixed(3)),
      })),
    [],
  )

  return (
    <div className="h-[260px] w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 10, right: 20, left: 4, bottom: 8 }}>
          <CartesianGrid strokeDasharray="3 3" stroke={palette.grid} />
          <XAxis
            dataKey="train_n"
            tick={{ fill: palette.axis, fontSize: 12 }}
            label={{
              value: t('Training sample size (n)', 'Ukuran sampel latih (n)'),
              position: 'insideBottom',
              offset: -4,
              fill: palette.axis,
              fontSize: 11,
            }}
          />
          <YAxis domain={[0.35, 0.85]} tick={{ fill: palette.axis, fontSize: 12 }} />
          <Tooltip contentStyle={tooltipStyle} />
          <Legend wrapperStyle={{ fontSize: '12px' }} />
          <Line
            type="monotone"
            dataKey="train_ap"
            name={t('Training AP', 'AP Latih')}
            stroke={palette.neutral}
            strokeDasharray="4 4"
            strokeWidth={2}
            dot={{ r: 3 }}
          />
          <Line
            type="monotone"
            dataKey="validation_ap"
            name={t('Validation AP', 'AP Validasi')}
            stroke={palette.primary}
            strokeWidth={2.5}
            dot={{ r: 4 }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}

export function RegularizationSweepChart() {
  const { theme } = useTheme()
  const { t } = useLanguage()
  const palette = getChartPalette(theme)
  const tooltipStyle = useTooltipStyle()

  const data = useMemo(
    () =>
      observatory.regularization_context.rf_sweep.map((r) => ({
        setting: r.config.replace('rf_', ''),
        train_ap: Number(r.train_pr_auc.toFixed(3)),
        val_ap: Number(r.val_pr_auc.toFixed(3)),
        gap: Number(r.pr_auc_gap.toFixed(3)),
      })),
    [],
  )

  return (
    <div className="h-[260px] w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 10, right: 20, left: 4, bottom: 8 }}>
          <CartesianGrid strokeDasharray="3 3" stroke={palette.grid} />
          <XAxis dataKey="setting" tick={{ fill: palette.axis, fontSize: 11 }} />
          <YAxis domain={[0.35, 1.0]} tick={{ fill: palette.axis, fontSize: 12 }} />
          <Tooltip contentStyle={tooltipStyle} />
          <Legend wrapperStyle={{ fontSize: '12px' }} />
          <Line
            type="monotone"
            dataKey="train_ap"
            name={t('Training AP', 'AP Latih')}
            stroke={palette.semantic.elevated}
            strokeWidth={2}
            dot={{ r: 3 }}
          />
          <Line
            type="monotone"
            dataKey="val_ap"
            name={t('Validation AP', 'AP Validasi')}
            stroke={palette.primary}
            strokeWidth={2.5}
            dot={{ r: 3 }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}

export function FeatureAblationChart() {
  const { theme } = useTheme()
  const { t } = useLanguage()
  const palette = getChartPalette(theme)
  const tooltipStyle = useTooltipStyle()

  const [selectedFamily, setSelectedFamily] = useState<string>('rf_regularized')
  const families = useMemo(
    () => Array.from(new Set(observatory.feature_ablation.rows.map((r) => r.family))),
    [],
  )

  const data = useMemo(
    () =>
      observatory.feature_ablation.rows
        .filter((r) => r.family === selectedFamily)
        .sort((a, b) => a.mean_outer_fold_ap - b.mean_outer_fold_ap)
        .map((r) => ({
          rep: r.representation.replaceAll('_', ' '),
          ap: Number(r.mean_outer_fold_ap.toFixed(3)),
          brier: Number(r.mean_outer_fold_brier.toFixed(4)),
        })),
    [selectedFamily],
  )

  return (
    <div>
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <span className="text-[12px] font-medium text-[var(--text-muted)]">
          {t('Estimator family:', 'Keluarga estimator:')}
        </span>
        {families.map((fam) => (
          <button
            key={fam}
            type="button"
            onClick={() => setSelectedFamily(fam)}
            className={[
              'rounded-[6px] border px-2.5 py-1 text-[12px] font-medium transition-colors',
              selectedFamily === fam
                ? 'border-[var(--accent)] bg-[var(--accent-soft)] text-[var(--accent-on-soft)]'
                : 'border-[var(--border)] bg-[var(--surface)] text-[var(--text-secondary)] hover:text-[var(--text)]',
            ].join(' ')}
          >
            {humanizeFamilyName(fam)}
          </button>
        ))}
      </div>
      <div className="h-[290px] w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} layout="vertical" margin={{ top: 6, right: 56, left: 10, bottom: 6 }}>
            <CartesianGrid strokeDasharray="3 3" stroke={palette.grid} horizontal={false} />
            <XAxis type="number" domain={[0.25, 0.56]} tick={{ fill: palette.axis, fontSize: 12 }} />
            <YAxis type="category" dataKey="rep" width={160} tick={{ fill: palette.axis, fontSize: 12 }} />
            <Tooltip contentStyle={tooltipStyle} />
            <Bar
              dataKey="ap"
              name={t('Mean outer-fold AP', 'Rata-rata AP outer-fold')}
              fill={palette.primary}
              radius={[0, 6, 6, 0]}
              maxBarSize={22}
            >
              <LabelList
                dataKey="ap"
                position="right"
                formatter={(v: number) => v.toFixed(3)}
                style={{ fill: palette.axis, fontSize: 11, fontWeight: 600 }}
              />
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}

export function CalibrationReliabilityChart() {
  const { theme } = useTheme()
  const { t } = useLanguage()
  const palette = getChartPalette(theme)
  const tooltipStyle = useTooltipStyle()

  const [family, setFamily] = useState<'rf_regularized' | 'xgboost' | 'ebm_additive' | 'spline_logistic'>(
    'rf_regularized',
  )

  const data = useMemo(() => {
    const bins = observatory.calibration.reliability_repeat_0[family] ?? []
    return bins.map((pt) => ({
      bin: Number(pt.mean_probability.toFixed(3)),
      diagonal: Number(pt.mean_probability.toFixed(3)),
      observed: Number(pt.observed_rate.toFixed(3)),
      ci_low: Number(pt.observed_rate_ci_95[0].toFixed(3)),
      ci_high: Number(pt.observed_rate_ci_95[1].toFixed(3)),
      n: pt.n,
      positive_n: pt.positive_n,
    }))
  }, [family])

  const calMetrics = observatory.calibration.mean_within_repeat_pooled[family]

  return (
    <div>
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <span className="text-[12px] font-medium text-[var(--text-muted)]">
          {t('Model family:', 'Keluarga model:')}
        </span>
        {(['rf_regularized', 'xgboost', 'ebm_additive', 'spline_logistic'] as const).map((fam) => (
          <button
            key={fam}
            type="button"
            onClick={() => setFamily(fam)}
            className={[
              'rounded-[6px] border px-2.5 py-1 text-[12px] font-medium transition-colors cursor-pointer',
              family === fam
                ? 'border-[var(--accent)] bg-[var(--accent-soft)] text-[var(--accent-on-soft)]'
                : 'border-[var(--border)] bg-[var(--surface)] text-[var(--text-secondary)] hover:text-[var(--text)]',
            ].join(' ')}
          >
            {humanizeFamilyName(fam)}
          </button>
        ))}
      </div>
      {calMetrics ? (
        <div className="mb-3 flex flex-wrap gap-3 text-[11.5px] font-mono-num text-[var(--text-muted)]">
          <span>Native Brier: {calMetrics.native.brier_score.toFixed(4)}</span>
          <span className="font-semibold text-[var(--accent)]">
            Sigmoid Brier: {calMetrics.sigmoid.brier_score.toFixed(4)}
          </span>
          <span>Isotonic Brier: {calMetrics.isotonic.brier_score.toFixed(4)}</span>
        </div>
      ) : null}
      <div className="h-[270px] w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 10, right: 20, left: 4, bottom: 14 }}>
            <CartesianGrid strokeDasharray="3 3" stroke={palette.grid} />
            <XAxis
              dataKey="bin"
              type="number"
              domain={[0, 0.85]}
              tick={{ fill: palette.axis, fontSize: 12 }}
              label={{
                value: t('Mean predicted probability', 'Rata-rata probabilitas model'),
                position: 'insideBottom',
                offset: -8,
                fill: palette.axis,
                fontSize: 11,
              }}
            />
            <YAxis domain={[0, 0.85]} tick={{ fill: palette.axis, fontSize: 12 }} />
            <Tooltip
              contentStyle={tooltipStyle}
              formatter={(value: number, name: string, item) => [
                `${(value * 100).toFixed(1)}% (n=${item.payload.n}, Yes=${item.payload.positive_n})`,
                name,
              ]}
            />
            <Legend wrapperStyle={{ fontSize: '12px' }} />
            <Line
              type="linear"
              dataKey="diagonal"
              name={t('Ideal calibration (y = x)', 'Kalibrasi ideal (y = x)')}
              stroke={palette.neutral}
              strokeDasharray="4 4"
              dot={false}
            />
            <Line
              type="monotone"
              dataKey="observed"
              name={t('Observed positive rate', 'Prevalensi tercatat')}
              stroke={palette.primary}
              strokeWidth={2.5}
              dot={{ r: 4 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}

export function PermutationImportanceChart() {
  const { theme } = useTheme()
  const { t } = useLanguage()
  const palette = getChartPalette(theme)
  const tooltipStyle = useTooltipStyle()

  const data = useMemo(
    () =>
      [...observatory.explainability.rf_permutation.rows]
        .sort((a, b) => a.ap_drop_mean - b.ap_drop_mean)
        .map((r) => ({
          feature: humanizeFeatureName(r.feature),
          ap_drop: Number(r.ap_drop_mean.toFixed(4)),
          sd: Number((r.ap_drop_fold_sd ?? 0).toFixed(4)),
          brier_inc: Number(r.brier_increase_mean.toFixed(4)),
        })),
    [],
  )

  return (
    <div className="h-[340px] w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ top: 6, right: 64, left: 10, bottom: 6 }}>
          <CartesianGrid strokeDasharray="3 3" stroke={palette.grid} horizontal={false} />
          <XAxis type="number" tick={{ fill: palette.axis, fontSize: 12 }} />
          <YAxis type="category" dataKey="feature" width={220} tick={{ fill: palette.axis, fontSize: 11.5 }} />
          <Tooltip
            contentStyle={tooltipStyle}
            formatter={(value: number, _name, item) => [
              `${value.toFixed(4)} (± ${item.payload.sd.toFixed(4)})`,
              t('Mean held-out AP drop', 'Rata-rata penurunan AP held-out'),
            ]}
          />
          <Bar dataKey="ap_drop" fill={palette.primary} radius={[0, 6, 6, 0]} maxBarSize={20}>
            <LabelList
              dataKey="ap_drop"
              position="right"
              formatter={(v: number) => v.toFixed(3)}
              style={{ fill: palette.axis, fontSize: 11, fontWeight: 600 }}
            />
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

export function DescriptiveBandsChart() {
  const { theme } = useTheme()
  const { t } = useLanguage()
  const palette = getChartPalette(theme)
  const tooltipStyle = useTooltipStyle()

  const [repeatIdx, setRepeatIdx] = useState<number>(0)
  const bandData = useMemo(() => {
    const rep = observatory.descriptive_bands.repeats.find((r) => r.repeat === repeatIdx)
      ?? observatory.descriptive_bands.repeats[0]
    return rep.rows.map((r) => ({
      band: r.band,
      observed: Number((r.observed_rate * 100).toFixed(1)),
      predicted: Number((r.mean_probability * 100).toFixed(1)),
      n: r.n,
      positive_n: r.positive_n,
      ci: `${(r.observed_rate_ci_95[0] * 100).toFixed(1)}–${(r.observed_rate_ci_95[1] * 100).toFixed(1)}%`,
    }))
  }, [repeatIdx])

  return (
    <div>
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <span className="text-[12px] font-medium text-[var(--text-muted)]">
          {t('Cross-validation repeat:', 'Pengulangan validasi silang:')}
        </span>
        {observatory.descriptive_bands.repeats.map((r) => (
          <button
            key={r.repeat}
            type="button"
            onClick={() => setRepeatIdx(r.repeat)}
            className={[
              'rounded-[6px] border px-2.5 py-1 text-[12px] font-medium transition-colors',
              repeatIdx === r.repeat
                ? 'border-[var(--accent)] bg-[var(--accent-soft)] text-[var(--accent-on-soft)]'
                : 'border-[var(--border)] bg-[var(--surface)] text-[var(--text-secondary)] hover:text-[var(--text)]',
            ].join(' ')}
          >
            {t(`Repeat ${r.repeat + 1}`, `Ulang ${r.repeat + 1}`)}
          </button>
        ))}
      </div>
      <div className="h-[250px] w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={bandData} margin={{ top: 10, right: 20, left: 4, bottom: 8 }}>
            <CartesianGrid strokeDasharray="3 3" stroke={palette.grid} vertical={false} />
            <XAxis dataKey="band" tick={{ fill: palette.axis, fontSize: 12 }} />
            <YAxis domain={[0, 70]} unit="%" tick={{ fill: palette.axis, fontSize: 12 }} />
            <Tooltip
              contentStyle={tooltipStyle}
              formatter={(value: number, name: string, item) => [
                `${value.toFixed(1)}% (n=${item.payload.n}, Yes=${item.payload.positive_n}, 95% CI: ${item.payload.ci})`,
                name,
              ]}
            />
            <Legend wrapperStyle={{ fontSize: '12px' }} />
            <Bar
              dataKey="observed"
              name={t('Observed positive rate (%)', 'Prevalensi tercatat (%)')}
              fill={palette.primary}
              radius={[6, 6, 0, 0]}
              maxBarSize={34}
            />
            <Bar
              dataKey="predicted"
              name={t('Mean predicted probability (%)', 'Rata-rata probabilitas model (%)')}
              fill={palette.secondary}
              radius={[6, 6, 0, 0]}
              maxBarSize={34}
            />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}

export function DescriptiveSpectrum({ probabilityPercent }: { probabilityPercent: number }) {
  const { t } = useLanguage()
  const clamped = Math.max(0, Math.min(100, probabilityPercent))

  return (
    <div className="rounded-[10px] border border-[var(--border)] bg-[var(--surface-subtle)] p-4">
      <div className="flex items-center justify-between text-[12px] font-medium text-[var(--text-muted)]">
        <span>{t('Descriptive probability range (not clinical thresholds)', 'Rentang probabilitas deskriptif (bukan ambang klinis)')}</span>
        <span className="font-mono-num font-semibold text-[var(--text)]">{clamped.toFixed(1)}%</span>
      </div>
      <div className="relative mt-3 h-3 w-full overflow-hidden rounded-full bg-[var(--border)] flex">
        <div className="h-full bg-[var(--success)]/65" style={{ width: '20%' }} />
        <div className="h-full bg-[var(--warning)]/70" style={{ width: '15%' }} />
        <div className="h-full bg-[var(--danger)]/65" style={{ width: '65%' }} />
      </div>
      <div className="relative mt-1 h-4 w-full">
        <div
          className="absolute -top-4 h-5 w-1 -translate-x-1/2 rounded-full bg-[var(--text)]"
          style={{ left: `${clamped}%` }}
          aria-hidden="true"
        />
      </div>
      <div className="mt-1 flex justify-between text-[11px] font-mono-num text-[var(--text-muted)]">
        <span>0%</span>
        <span>20% (0.20)</span>
        <span>35% (0.35)</span>
        <span>100%</span>
      </div>
    </div>
  )
}

export function ClusteringDiagnosticsChart() {
  const { theme } = useTheme()
  const { t } = useLanguage()
  const palette = getChartPalette(theme)
  const tooltipStyle = useTooltipStyle()

  const data = useMemo(
    () =>
      observatory.clustering_context.k_diagnostics.map((d) => ({
        k: `k=${d.k}`,
        silhouette: Number(d.silhouette_score.toFixed(3)),
        ari: Number(d.subsample_ari_mean.toFixed(3)),
      })),
    [],
  )

  return (
    <div className="h-[250px] w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 10, right: 20, left: 4, bottom: 8 }}>
          <CartesianGrid strokeDasharray="3 3" stroke={palette.grid} />
          <XAxis dataKey="k" tick={{ fill: palette.axis, fontSize: 12 }} />
          <YAxis domain={[0, 1]} tick={{ fill: palette.axis, fontSize: 12 }} />
          <Tooltip contentStyle={tooltipStyle} />
          <Legend wrapperStyle={{ fontSize: '12px' }} />
          <ReferenceLine x={`k=${observatory.clustering_context.selected_k}`} stroke={palette.neutral} strokeDasharray="3 3" />
          <Line
            type="monotone"
            dataKey="silhouette"
            name={t('Silhouette score', 'Skor siluet')}
            stroke={palette.secondary}
            strokeWidth={2}
            dot={{ r: 4 }}
          />
          <Line
            type="monotone"
            dataKey="ari"
            name={t('Subsample ARI stability', 'Stabilitas ARI subsampel')}
            stroke={palette.primary}
            strokeWidth={2.5}
            dot={{ r: 4 }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}
