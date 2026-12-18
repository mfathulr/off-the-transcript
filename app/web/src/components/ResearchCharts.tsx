import { useEffect, useMemo, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  LabelList,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { ChevronDown, ChevronUp } from 'lucide-react'
import { useLanguage } from '@/context/LanguageContext'
import { getChartPalette, useTheme, type ThemeMode } from '@/context/ThemeContext'
import { getBandCopy, getOutcomeSignal } from '@/lib/i18n'
import {
  edaAggregates,
  humanizeOrTerm,
  parseWilsonBounds,
  type Distribution,
  type InteractionMatrix,
  type OddsRatioTerm,
} from '@/lib/researchData'
import { BAND_META, formatScoreDisplay, type BandKey } from '@/lib/scoring'

export interface GradientDatum {
  label: string
  rate: number
  n: number
  wilson: string
  color: string
  isBaseline?: boolean
}

export function getContextGradientData(theme: ThemeMode, lang: 'en' | 'id'): GradientDatum[] {
  const relFriend = edaAggregates.interactions.relationship_friend_circle?.rows ?? []
  const findRow = (row: string, col: string) => relFriend.find((r) => r.row === row && r.col === col)

  const singleNo = findRow('Single', 'No')
  const singleYes = findRow('Single', 'Yes')
  const relNo = findRow('In a Relationship', 'No')
  const relYes = findRow('In a Relationship', 'Yes')
  const ov = edaAggregates.dataset_overview
  const palette = getChartPalette(theme)

  const isId = lang === 'id'
  return [
    {
      label: isId
        ? `Lajang · Tanpa lingkar teman (n=${singleNo?.n ?? 607})`
        : `Single · No friend circle (n=${singleNo?.n ?? 607})`,
      rate: singleNo?.yes_rate_percent ?? 44.5,
      n: singleNo?.n ?? 607,
      wilson: singleNo?.wilson_95_percent ?? '40.6-48.5',
      color: palette.semantic.elevated,
    },
    {
      label: isId
        ? `Lajang · Ada lingkar teman (n=${singleYes?.n ?? 1626})`
        : `Single · Has friend circle (n=${singleYes?.n ?? 1626})`,
      rate: singleYes?.yes_rate_percent ?? 32.8,
      n: singleYes?.n ?? 1626,
      wilson: singleYes?.wilson_95_percent ?? '30.6-35.2',
      color: palette.fourth,
    },
    {
      label: isId
        ? `Rata-rata data latih (n=${ov.train_rows.toLocaleString()})`
        : `Training cohort average (n=${ov.train_rows.toLocaleString()})`,
      rate: Number(ov.train_yes_rate_percent.toFixed(1)),
      n: ov.train_rows,
      wilson: '25.5-28.4',
      color: palette.neutral,
      isBaseline: true,
    },
    {
      label: isId
        ? `Menjalin Hubungan · Tanpa lingkar teman (n=${relNo?.n ?? 310})`
        : `In a Relationship · No friend circle (n=${relNo?.n ?? 310})`,
      rate: relNo?.yes_rate_percent ?? 19.4,
      n: relNo?.n ?? 310,
      wilson: relNo?.wilson_95_percent ?? '15.3-24.1',
      color: palette.primary,
    },
    {
      label: isId
        ? `Menjalin Hubungan · Ada lingkar teman (n=${relYes?.n ?? 863})`
        : `In a Relationship · Has friend circle (n=${relYes?.n ?? 863})`,
      rate: relYes?.yes_rate_percent ?? 8.6,
      n: relYes?.n ?? 863,
      wilson: relYes?.wilson_95_percent ?? '6.9-10.6',
      color: palette.secondary,
    },
  ]
}

export function useCompactMobile() {
  const [compact, setCompact] = useState(() =>
    typeof window !== 'undefined' ? window.matchMedia('(max-width: 639px)').matches : false,
  )
  useEffect(() => {
    if (typeof window === 'undefined') return
    const mq = window.matchMedia('(max-width: 639px)')
    const sync = () => setCompact(mq.matches)
    sync()
    mq.addEventListener('change', sync)
    return () => mq.removeEventListener('change', sync)
  }, [])
  return compact
}

export function ContextGradientChart() {
  const { theme } = useTheme()
  const { lang, t } = useLanguage()
  const palette = getChartPalette(theme)
  const isMobile = useCompactMobile()
  const data = useMemo(() => getContextGradientData(theme, lang), [theme, lang])

  if (isMobile) {
    return (
      <div
        className="w-full space-y-3"
        role="img"
        aria-label="Observed Depression=Yes rate across relationship and friend circle strata in training data"
      >
        {data.map((row) => (
          <div key={row.label} className="space-y-1">
            <div className="flex items-baseline justify-between gap-2 text-[12px]">
              <span className="font-medium text-[var(--text)]">{row.label}</span>
              <span className="font-mono-num font-semibold text-[var(--text)] shrink-0">
                {row.rate.toFixed(1)}%
              </span>
            </div>
            <div className="h-2.5 w-full overflow-hidden rounded-full bg-[var(--surface-subtle)]">
              <div
                style={{ width: `${Math.min(100, (row.rate / 50) * 100)}%`, backgroundColor: row.color }}
                className="h-full rounded-full"
              />
            </div>
            <div className="font-mono-num text-[11px] text-[var(--text-muted)]">
              95% Wilson CI: {row.wilson}%
            </div>
          </div>
        ))}
      </div>
    )
  }

  return (
    <div
      className="w-full"
      role="img"
      aria-label="Observed Depression=Yes rate across relationship and friend circle strata in training data"
    >
      <ResponsiveContainer width="100%" height={248}>
        <BarChart data={data} layout="vertical" margin={{ top: 4, right: 52, left: 8, bottom: 8 }}>
          <CartesianGrid horizontal={false} stroke={palette.grid} strokeDasharray="3 3" />
          <XAxis
            type="number"
            domain={[0, 52]}
            tickFormatter={(v) => `${v}%`}
            tick={{ fontSize: 11, fill: palette.axis, fontFamily: 'JetBrains Mono' }}
            axisLine={{ stroke: palette.grid }}
            tickLine={false}
          />
          <YAxis
            type="category"
            dataKey="label"
            width={235}
            tick={{ fontSize: 12, fill: palette.text }}
            axisLine={false}
            tickLine={false}
          />
          <Tooltip
            cursor={{ fill: palette.cursorFill }}
            content={({ active, payload }) => {
              if (!active || !payload?.length) return null
              const row = payload[0].payload as GradientDatum
              return (
                <div
                  className="rounded-[8px] border border-[var(--border)] px-3 py-2 text-[12px]"
                  style={{
                    backgroundColor: 'var(--chart-tooltip-bg)',
                    color: 'var(--chart-tooltip-text)',
                    boxShadow: 'var(--shadow-md)',
                  }}
                >
                  <div className="font-semibold">{row.label}</div>
                  <div className="mt-1 font-mono-num text-[var(--accent)]">
                    {t('Observed rate:', 'Prevalensi tercatat:')} <strong>{row.rate.toFixed(1)}%</strong>
                  </div>
                  <div className="font-mono-num text-[var(--text-muted)]">95% Wilson CI: {row.wilson}%</div>
                </div>
              )
            }}
          />
          <Bar dataKey="rate" radius={[0, 4, 4, 0]} barSize={22} isAnimationActive={false}>
            {data.map((entry) => (
              <Cell key={entry.label} fill={entry.color} />
            ))}
            <LabelList
              dataKey="rate"
              position="right"
              formatter={(v: number) => `${v.toFixed(1)}%`}
              style={{ fontSize: 12, fill: palette.text, fontWeight: 600, fontFamily: 'JetBrains Mono' }}
            />
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

export function DistributionBarChart({
  distribution,
  tone = 'primary',
  showTableToggle = true,
}: {
  distribution: Distribution
  tone?: 'primary' | 'danger'
  showTableToggle?: boolean
}) {
  const { theme } = useTheme()
  const { t } = useLanguage()
  const palette = getChartPalette(theme)
  const isMobile = useCompactMobile()
  const barColor = tone === 'danger' ? palette.semantic.elevated : palette.primary
  const [showTable, setShowTable] = useState(false)

  const chartData = useMemo(
    () =>
      distribution.points.map((pt) => {
        const [lo, hi] = parseWilsonBounds(pt.wilson_95_percent)
        return {
          ...pt,
          displayLabel: `${pt.label} (n=${pt.count.toLocaleString()})`,
          ciLow: lo,
          ciHigh: hi,
        }
      }),
    [distribution],
  )

  const maxRate = Math.max(55, Math.ceil(Math.max(...chartData.map((d) => d.ciHigh || d.yes_rate_percent)) / 10) * 10)
  const height = Math.max(190, chartData.length * 42 + 34)

  return (
    <div className="w-full">
      {isMobile ? (
        <div className="space-y-3" role="img" aria-label={distribution.title}>
          {chartData.map((pt) => (
            <div key={pt.label} className="space-y-1">
              <div className="flex items-baseline justify-between gap-2 text-[12px]">
                <span className="font-medium text-[var(--text)]">{pt.displayLabel}</span>
                <span className="font-mono-num font-semibold text-[var(--text)] shrink-0">
                  {pt.yes_rate_percent.toFixed(1)}%
                </span>
              </div>
              <div className="h-2.5 w-full overflow-hidden rounded-full bg-[var(--surface-subtle)]">
                <div
                  style={{ width: `${Math.min(100, (pt.yes_rate_percent / maxRate) * 100)}%`, backgroundColor: barColor }}
                  className="h-full rounded-full"
                />
              </div>
              <div className="font-mono-num text-[11px] text-[var(--text-muted)]">
                95% Wilson CI: {pt.wilson_95_percent}% ({pt.yes_count}/{pt.count})
              </div>
            </div>
          ))}
        </div>
      ) : (
        <ResponsiveContainer width="100%" height={height}>
          <BarChart data={chartData} layout="vertical" margin={{ top: 4, right: 54, left: 6, bottom: 8 }}>
            <CartesianGrid horizontal={false} stroke={palette.grid} strokeDasharray="3 3" />
            <XAxis
              type="number"
              domain={[0, Math.min(105, maxRate + 6)]}
              tickFormatter={(v) => `${v}%`}
              tick={{ fontSize: 11, fill: palette.axis, fontFamily: 'JetBrains Mono' }}
              axisLine={{ stroke: palette.grid }}
              tickLine={false}
            />
            <YAxis
              type="category"
              dataKey="displayLabel"
              width={195}
              tick={{ fontSize: 12, fill: palette.text }}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip
              cursor={{ fill: palette.cursorFill }}
              content={({ active, payload }) => {
                if (!active || !payload?.length) return null
                const pt = payload[0].payload as Distribution['points'][number]
                return (
                  <div
                    className="rounded-[8px] border border-[var(--border)] px-3 py-2 text-[12px]"
                    style={{
                      backgroundColor: 'var(--chart-tooltip-bg)',
                      color: 'var(--chart-tooltip-text)',
                      boxShadow: 'var(--shadow-md)',
                    }}
                  >
                    <div className="font-semibold">{pt.label}</div>
                    <div className="mt-1 font-mono-num text-[var(--accent)]">
                      {pt.yes_rate_percent.toFixed(1)}% ({pt.yes_count} / {pt.count})
                    </div>
                    <div className="font-mono-num text-[var(--text-muted)]">95% Wilson CI: {pt.wilson_95_percent}%</div>
                  </div>
                )
              }}
            />
            <Bar dataKey="yes_rate_percent" fill={barColor} radius={[0, 4, 4, 0]} barSize={22} isAnimationActive={false}>
              <LabelList
                dataKey="yes_rate_percent"
                position="right"
                formatter={(v: number) => `${v.toFixed(1)}%`}
                style={{ fontSize: 12, fill: palette.text, fontWeight: 600, fontFamily: 'JetBrains Mono' }}
              />
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      )}

      {showTableToggle ? (
        <div className="mt-3">
          <button
            type="button"
            onClick={() => setShowTable((prev) => !prev)}
            className="inline-flex min-h-[44px] items-center gap-1.5 py-2 text-[13px] font-medium text-[var(--accent)] hover:underline"
          >
            {showTable ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
            {showTable
              ? t('Hide exact counts & 95% Wilson CIs', 'Sembunyikan angka rinci & 95% Wilson CI')
              : t('Inspect exact counts & 95% Wilson CIs', 'Lihat jumlah rinci & 95% Wilson CI')}
          </button>

          {showTable ? (
            <div className="mt-2.5 overflow-x-auto rounded-[8px] border border-[var(--border)] bg-[var(--surface)]">
              <table className="w-full text-left text-[13px] border-collapse">
                <thead>
                  <tr className="border-b border-[var(--border)] bg-[var(--surface-subtle)] text-[12px] font-semibold text-[var(--text)]">
                    <th className="px-3 py-2.5">{t('Category', 'Kategori')}</th>
                    <th className="px-3 py-2.5 text-right">n</th>
                    <th className="px-3 py-2.5 text-right">{t('Yes count', 'Jumlah Yes')}</th>
                    <th className="px-3 py-2.5 text-right">{t('Rate (%)', 'Persentase (%)')}</th>
                    <th className="px-3 py-2.5 text-right">95% Wilson CI</th>
                  </tr>
                </thead>
                <tbody>
                  {distribution.points.map((pt) => (
                    <tr key={pt.label} className="border-b border-[var(--border)]/70 last:border-0">
                      <td className="px-3 py-2 font-medium text-[var(--text)]">{pt.label}</td>
                      <td className="px-3 py-2 text-right font-mono-num">{pt.count.toLocaleString()}</td>
                      <td className="px-3 py-2 text-right font-mono-num">{pt.yes_count.toLocaleString()}</td>
                      <td className="px-3 py-2 text-right font-mono-num font-semibold">
                        {pt.yes_rate_percent.toFixed(1)}%
                      </td>
                      <td className="px-3 py-2 text-right font-mono-num text-[var(--text-secondary)]">
                        {pt.wilson_95_percent}%
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : null}
        </div>
      ) : null}
    </div>
  )
}

export function InteractionHeatmap({ matrix }: { matrix: InteractionMatrix }) {
  const { theme } = useTheme()
  const { t } = useLanguage()
  const rows = useMemo(() => Array.from(new Set(matrix.rows.map((r) => r.row))), [matrix])
  const cols = useMemo(() => Array.from(new Set(matrix.rows.map((r) => r.col))), [matrix])
  const lookup = useMemo(() => {
    const map = new Map<string, InteractionMatrix['rows'][number]>()
    for (const r of matrix.rows) {
      map.set(`${r.row}__${r.col}`, r)
    }
    return map
  }, [matrix])

  function cellTone(rate: number): { bg: string; text: string; border: string } {
    if (theme === 'dark') {
      if (rate >= 38) return { bg: '#7F1D1D', text: '#FEE2E2', border: '#B91C1C' }
      if (rate >= 28) return { bg: '#78350F', text: '#FEF3C7', border: '#B45309' }
      if (rate >= 18) return { bg: '#1E293B', text: '#F8FAFC', border: '#334155' }
      if (rate >= 10) return { bg: '#1B304B', text: '#DBEAFE', border: '#2563EB' }
      return { bg: '#143323', text: '#DCFCE7', border: '#166534' }
    }
    if (rate >= 38) return { bg: '#991B1B', text: '#FFFFFF', border: '#991B1B' }
    if (rate >= 28) return { bg: '#FEF3C7', text: '#78350F', border: '#F59E0B' }
    if (rate >= 18) return { bg: '#F1F5F9', text: '#0C1421', border: '#CBD5E1' }
    if (rate >= 10) return { bg: '#DBEAFE', text: '#1E3A8A', border: '#93C5FD' }
    return { bg: '#DCFCE7', text: '#14532D', border: '#86EFAC' }
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[420px] border-separate border-spacing-1.5 text-[13px]">
        <thead>
          <tr>
            <th className="p-2 text-left text-[12px] font-medium text-[var(--text-muted)]">
              {t('Stratum', 'Strata')}
            </th>
            {cols.map((col) => (
              <th key={col} className="p-2 text-center text-[12px] font-semibold text-[var(--text)]">
                {col}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row}>
              <th className="p-2 text-left text-[12.5px] font-semibold text-[var(--text)] whitespace-nowrap">{row}</th>
              {cols.map((col) => {
                const cell = lookup.get(`${row}__${col}`)
                if (!cell) {
                  return (
                    <td
                      key={col}
                      className="rounded-[8px] border border-[var(--border)] bg-[var(--surface-subtle)] p-3 text-center text-[var(--text-muted)]"
                    >
                      N/A
                    </td>
                  )
                }
                const tone = cellTone(cell.yes_rate_percent)
                return (
                  <td
                    key={col}
                    style={{ backgroundColor: tone.bg, color: tone.text, borderColor: tone.border }}
                    className="rounded-[8px] border px-3 py-3 text-center"
                    title={`${row} × ${col}: ${cell.yes_rate_percent.toFixed(1)}% (${cell.yes_n}/${cell.n}), 95% Wilson CI ${cell.wilson_95_percent}%`}
                  >
                    <div className="font-mono-num text-[15px] font-semibold leading-tight">
                      {cell.yes_rate_percent.toFixed(1)}%
                    </div>
                    <div className="mt-0.5 font-mono-num text-[11px] opacity-90">
                      n={cell.n} · CI {cell.wilson_95_percent}
                    </div>
                  </td>
                )
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export function OddsRatioForestPlot({ terms }: { terms: OddsRatioTerm[] }) {
  const { theme } = useTheme()
  const { t } = useLanguage()
  const palette = getChartPalette(theme)
  const ordered = useMemo(
    () =>
      [...terms]
        .filter((t) => Number.isFinite(t.adjusted_odds_ratio) && t.ci_95_high < 50)
        .sort((a, b) => b.adjusted_odds_ratio - a.adjusted_odds_ratio),
    [terms],
  )

  const minOr = 0.15
  const maxOr = 6.0
  const toPercent = (val: number) => {
    const clamped = Math.max(minOr, Math.min(maxOr, val))
    return ((Math.log(clamped) - Math.log(minOr)) / (Math.log(maxOr) - Math.log(minOr))) * 100
  }
  const refLinePct = toPercent(1.0)
  const ticks = [0.2, 0.5, 1.0, 2.0, 4.0]

  return (
    <div className="w-full overflow-x-auto">
      <div className="min-w-[540px]">
        <div className="grid grid-cols-[220px_1fr_140px] items-center gap-3 pb-2 text-[12px] font-semibold text-[var(--text-secondary)] border-b border-[var(--border)]">
          <div>{t('Predictor term (HC3 GLM)', 'Term prediktor (HC3 GLM)')}</div>
          <div className="relative h-5">
            {ticks.map((t) => (
              <span
                key={t}
                style={{ left: `${toPercent(t)}%` }}
                className="absolute -translate-x-1/2 font-mono-num text-[11px]"
              >
                {t}x
              </span>
            ))}
          </div>
          <div className="text-right">Adj. OR (95% CI)</div>
        </div>

        <div className="divide-y divide-[var(--border)]/70">
          {ordered.map((row) => {
            const loPct = toPercent(row.ci_95_low)
            const hiPct = toPercent(row.ci_95_high)
            const ptPct = toPercent(row.adjusted_odds_ratio)
            const significant = row.p_value_robust < 0.05
            const dotColor = !significant
              ? palette.neutral
              : row.adjusted_odds_ratio > 1
                ? palette.semantic.elevated
                : palette.secondary

            return (
              <div key={row.term} className="grid grid-cols-[220px_1fr_140px] items-center gap-3 py-2.5 text-[12.5px]">
                <div className="font-medium text-[var(--text)]">{humanizeOrTerm(row.term)}</div>
                <div className="relative h-5">
                  <div
                    style={{ left: `${refLinePct}%` }}
                    className="absolute top-0 bottom-0 w-px border-l border-dashed border-[var(--border-strong)]"
                    aria-hidden="true"
                  />
                  <div
                    style={{ left: `${loPct}%`, width: `${Math.max(0.8, hiPct - loPct)}%`, backgroundColor: dotColor }}
                    className="absolute top-1/2 h-[2px] -translate-y-1/2 opacity-85"
                  />
                  <div
                    style={{ left: `${ptPct}%`, backgroundColor: dotColor }}
                    className="absolute top-1/2 h-2.5 w-2.5 -translate-x-1/2 -translate-y-1/2 rounded-full ring-2 ring-[var(--surface)]"
                  />
                </div>
                <div className="text-right font-mono-num text-[12px]">
                  <span className={significant ? 'font-semibold text-[var(--text)]' : 'text-[var(--text-muted)]'}>
                    {row.adjusted_odds_ratio.toFixed(2)}
                  </span>{' '}
                  <span className="text-[11px] text-[var(--text-muted)]">
                    ({row.ci_95_low.toFixed(2)}–{row.ci_95_high.toFixed(2)})
                  </span>
                </div>
              </div>
            )
          })}
        </div>
        <p className="mt-3 text-[12px] text-[var(--text-muted)]">
          {t(
            'Logarithmic scale centered at OR = 1.0 (dashed line). Values above 1.0 associate with higher recorded Depression=Yes odds after adjusting for all 10 predictors simultaneously; observational survey evidence only.',
            'Skala logaritmik berpusat pada OR = 1,0 (garis putus-putus). Nilai di atas 1,0 berasosiasi dengan odds Depression=Yes lebih tinggi setelah menyesuaikan 10 prediktor sekaligus; bukti survei observasional saja.',
          )}
        </p>
      </div>
    </div>
  )
}

export function ScoreSpectrum({
  probability,
  probabilityPercent,
  bandKey,
  lowerCutoffPercent = 20,
  elevatedCutoffPercent = 35,
}: {
  probability: number | null | undefined
  probabilityPercent: number
  bandKey: BandKey
  lowerCutoffPercent?: number
  elevatedCutoffPercent?: number
}) {
  const { lang, t } = useLanguage()
  const bandMeta = BAND_META[bandKey]
  const bandCopy = getBandCopy(bandKey, lang)
  const signal = getOutcomeSignal(bandKey, probability, probabilityPercent, lang)
  const formatted = formatScoreDisplay(
    probability,
    probabilityPercent,
    bandKey,
    lowerCutoffPercent,
    elevatedCutoffPercent,
    lang,
  )

  return (
    <div className="w-full">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="text-[12px] font-medium text-[var(--text-muted)]">
            {t(
              'Uncalibrated probability score',
              'Persentase probabilitas model (belum terkalibrasi)',
            )}
          </div>
          <div className="mt-1 flex flex-wrap items-baseline gap-2.5">
            <span className="font-mono-num text-[32px] md:text-[36px] font-bold leading-[1.15] tracking-tight text-[var(--text)]">
              {formatted.displayText}
            </span>
            {probability != null ? (
              <span className="font-mono-num text-[13px] text-[var(--text-muted)]">
                (p = {probability.toFixed(4)})
              </span>
            ) : null}
          </div>
        </div>
        <span
          style={{
            backgroundColor: bandMeta.pillBgVar,
            color: bandMeta.pillTextVar,
            borderColor: bandMeta.pillBorderVar,
          }}
          className="inline-flex items-center rounded-[6px] border px-3 py-1 text-[12px] font-semibold"
        >
          {bandCopy.title}
        </span>
      </div>

      {formatted.precisionNote ? (
        <p className="mt-2 text-[13px] text-[var(--text-secondary)]">{formatted.precisionNote}</p>
      ) : null}

      <dl className="mt-4 grid grid-cols-1 gap-3 rounded-[8px] bg-[var(--surface-subtle)] px-3.5 py-3 sm:grid-cols-2">
        <div>
          <dt className="text-[11px] font-semibold uppercase tracking-wide text-[var(--text-muted)]">
            {t('3-zone depression signal', 'Sinyal depresi (3 zona)')}
          </dt>
          <dd className="mt-0.5 text-[13px] font-semibold text-[var(--text)]">
            {signal.zoneVerdict}
          </dd>
        </div>
        <div>
          <dt className="text-[11px] font-semibold uppercase tracking-wide text-[var(--text-muted)]">
            {t(
              `Binary cutoff ref. (@ ${signal.cutoffValue.toFixed(2)})`,
              `Referensi cutoff biner (@ ${signal.cutoffValue.toFixed(2).replace('.', ',')})`,
            )}
          </dt>
          <dd className="mt-0.5 font-mono-num text-[12px] font-semibold text-[var(--text)]">
            {signal.binaryVerdict}
          </dd>
        </div>
      </dl>

      <div className="mt-5">
        <div
          className="relative flex h-3 w-full overflow-visible rounded-full"
          role="img"
          aria-label={`Three-zone score spectrum showing ${formatted.displayText} in ${bandCopy.title}`}
        >
          <div className="h-full w-[20%] rounded-l-full bg-[var(--band-lower)]" />
          <div className="h-full w-[15%] bg-[var(--band-gray)]" />
          <div className="h-full w-[65%] rounded-r-full bg-[var(--band-elevated)]" />
          {formatted.markerPercent != null ? (
            <div
              style={{ left: `${formatted.markerPercent}%` }}
              className="absolute -top-1.5 -bottom-1.5 w-[3px] -translate-x-1/2 rounded-full bg-[var(--text)] ring-2 ring-[var(--surface)]"
            />
          ) : null}
        </div>
        <div className="mt-2 flex justify-between font-mono-num text-[11px] text-[var(--text-muted)]">
          <span>0%</span>
          <span>{t('Lower < 20%', 'Rendah < 20%')}</span>
          <span>{t('Gray 20–<35%', 'Abu-abu 20–<35%')}</span>
          <span>{t('Elevated >= 35%', 'Tinggi >= 35%')}</span>
          <span>100%</span>
        </div>
      </div>
    </div>
  )
}
