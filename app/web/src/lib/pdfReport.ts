import { jsPDF } from 'jspdf'
import type { Lang } from '@/context/LanguageContext'
import type { PredictionPayload } from './api'
import { getBandCopy, getSubgroupWarningText } from './i18n'
import { modelObservatory } from './researchData'
import { formatScoreDisplay, type ValidatedScreeningPayload } from './scoring'

interface ReportInput {
  participantName: string
  universityName: string
  features: ValidatedScreeningPayload
  prediction: PredictionPayload
  lang?: Lang
}

function cleanField(value: string, maxLen = 40): string {
  const s = value.replace(/\s+/g, ' ').trim()
  if (!s) return 'Not specified'
  return s.length > maxLen ? `${s.slice(0, maxLen - 3)}...` : s
}

function formatLivingCost(amount: number, currency: string): string {
  const formatted = Number.isInteger(amount)
    ? amount.toLocaleString('en-US')
    : amount.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
  return `${formatted} ${currency}`
}

/**
 * Generate a compact 1-page A4 vector PDF purely in browser memory (zero persistence, zero API logging).
 */
export function downloadSimulationReportPdf({
  participantName,
  universityName,
  features,
  prediction,
  lang = 'en',
}: ReportInput): void {
  const doc = new jsPDF({ orientation: 'portrait', unit: 'mm', format: 'a4' })
  const pageW = 210
  const margin = 14
  const contentW = pageW - margin * 2

  const bandKey = prediction.risk_band_key
  const bandCopy = getBandCopy(bandKey, lang)
  const formatted = formatScoreDisplay(
    prediction.probability,
    prediction.probability_percent,
    bandKey,
    prediction.lower_cutoff_percent,
    prediction.elevated_cutoff_percent,
  )
  const holdoutBand = modelObservatory.risk_bands.holdout.find((b) => b.band_key === bandKey)
  const subgroupWarning = getSubgroupWarningText(features.Relationship_status, lang)
  const nowStr = new Date().toISOString().slice(0, 16).replace('T', ' ') + ' UTC'

  // Page background (Cloud White #F8FAFC)
  doc.setFillColor(248, 250, 252)
  doc.rect(0, 0, pageW, 297, 'F')

  // 1. Header Banner (Midnight Navy #0C1421)
  doc.setFillColor(12, 20, 33)
  doc.roundedRect(margin, 12, contentW, 24, 3, 3, 'F')

  doc.setTextColor(248, 250, 252)
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(18.5)
  doc.text('off the transcript.', margin + 6, 22.5)

  doc.setFont('helvetica', 'normal')
  doc.setFontSize(8.5)
  doc.setTextColor(148, 163, 184)
  doc.text('Student Mental Health Research · Screening Simulation Report', margin + 6, 30)

  doc.setDrawColor(37, 99, 235)
  doc.setFillColor(27, 48, 75)
  doc.roundedRect(pageW - margin - 56, 16, 50, 7.5, 2, 2, 'FD')
  doc.setTextColor(147, 197, 253)
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(7)
  doc.text('EDUCATIONAL · NON-CLINICAL', pageW - margin - 31, 20.8, { align: 'center' })

  doc.setFont('helvetica', 'normal')
  doc.setFontSize(7.2)
  doc.setTextColor(203, 213, 225)
  doc.text(`Generated: ${nowStr}`, pageW - margin - 6, 30, { align: 'right' })

  // 2. Participant & Model Context Strip
  let y = 41
  doc.setFillColor(241, 245, 249)
  doc.setDrawColor(226, 232, 240)
  doc.roundedRect(margin, y, contentW, 18, 2.5, 2.5, 'FD')

  const metaCols = [
    { label: 'NAME / CASE LABEL', value: cleanField(participantName, 34), x: margin + 6 },
    { label: 'UNIVERSITY / INSTITUTION', value: cleanField(universityName, 36), x: margin + 68 },
    { label: 'MODEL ARTIFACT', value: `Random Forest v${modelObservatory.version}`, x: margin + 134 },
  ]
  for (const col of metaCols) {
    doc.setFont('helvetica', 'bold')
    doc.setFontSize(6.8)
    doc.setTextColor(89, 105, 127)
    doc.text(col.label, col.x, y + 6.5)
    doc.setFontSize(9.5)
    doc.setTextColor(12, 20, 33)
    doc.text(col.value, col.x, y + 13)
  }

  // 3. Score Result & 3-Zone Spectrum
  y = 64
  doc.setFillColor(255, 255, 255)
  doc.setDrawColor(226, 232, 240)
  doc.roundedRect(margin, y, contentW, 66, 3, 3, 'FD')

  doc.setFont('helvetica', 'bold')
  doc.setFontSize(7.5)
  doc.setTextColor(89, 105, 127)
  doc.text('UNCALIBRATED MODEL SCORE', margin + 6, y + 8)

  doc.setFont('helvetica', 'bold')
  doc.setFontSize(26)
  doc.setTextColor(12, 20, 33)
  doc.text(formatted.displayText, margin + 6, y + 20)

  // Band pill
  const pillStyle: Record<string, { bg: [number, number, number]; fg: [number, number, number] }> = {
    lower: { bg: [220, 252, 231], fg: [22, 101, 52] },
    gray_zone: { bg: [254, 243, 199], fg: [146, 64, 14] },
    elevated: { bg: [254, 226, 226], fg: [185, 28, 28] },
  }
  const pillColors = pillStyle[bandKey]
  doc.setFillColor(...pillColors.bg)
  doc.roundedRect(pageW - margin - 76, y + 11, 70, 9.5, 4, 4, 'F')
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(8.2)
  doc.setTextColor(...pillColors.fg)
  doc.text(bandCopy.title, pageW - margin - 41, y + 16.9, { align: 'center' })

  // 3-zone spectrum bar
  const barX = margin + 6
  const barY = y + 28
  const barW = contentW - 12
  const barH = 4.5
  doc.setFillColor(13, 148, 136)
  doc.rect(barX, barY, barW * 0.2, barH, 'F')
  doc.setFillColor(180, 83, 9)
  doc.rect(barX + barW * 0.2, barY, barW * 0.15, barH, 'F')
  doc.setFillColor(185, 28, 28)
  doc.rect(barX + barW * 0.35, barY, barW * 0.65, barH, 'F')

  if (formatted.markerPercent != null) {
    const mx = barX + (barW * Math.max(0, Math.min(100, formatted.markerPercent))) / 100
    doc.setDrawColor(12, 20, 33)
    doc.setLineWidth(0.9)
    doc.line(mx, barY - 1.8, mx, barY + barH + 1.8)
    doc.setLineWidth(0.2)
  }

  doc.setFont('helvetica', 'normal')
  doc.setFontSize(7)
  doc.setTextColor(89, 105, 127)
  doc.text('0%', barX, barY + 8.5)
  doc.text('Lower < 20%', barX + barW * 0.1, barY + 8.5, { align: 'center' })
  doc.text('Gray 20-35%', barX + barW * 0.275, barY + 8.5, { align: 'center' })
  doc.text('Elevated >= 35%', barX + barW * 0.68, barY + 8.5, { align: 'center' })
  doc.text('100%', barX + barW, barY + 8.5, { align: 'right' })

  doc.setFont('helvetica', 'normal')
  doc.setFontSize(8.4)
  doc.setTextColor(12, 20, 33)
  const guidanceLines = doc.splitTextToSize(bandCopy.description, contentW - 12)
  doc.text(guidanceLines, margin + 6, y + 43)

  if (holdoutBand) {
    doc.setFillColor(241, 245, 249)
    doc.setDrawColor(226, 232, 240)
    doc.roundedRect(margin + 6, y + 54.5, contentW - 12, 8, 2, 2, 'FD')
    doc.setFontSize(7.6)
    doc.setTextColor(12, 20, 33)
    doc.text(
      `Observed holdout cohort in this band (n=893): ${holdoutBand.yes_count} / ${holdoutBand.n} records (${holdoutBand.observed_yes_percent.toFixed(1)}%) carried Depression=Yes (${holdoutBand.share_percent.toFixed(1)}% of holdout).`,
      margin + 9,
      y + 59.7,
    )
  }

  // 4. Submitted 10 Predictors Grid
  y = 135
  doc.setFillColor(255, 255, 255)
  doc.setDrawColor(217, 224, 217)
  doc.roundedRect(margin, y, contentW, 82, 3, 3, 'FD')

  doc.setFont('helvetica', 'bold')
  doc.setFontSize(7.5)
  doc.setTextColor(78, 96, 89)
  doc.text('SUBMITTED CONTEXT INPUTS (10 PREDICTORS)', margin + 6, y + 8)

  const rows: Array<[string, string, string, string]> = [
    ['Age', `${features.Age} years`, 'Gender', features.Gender],
    ['Family economic background', features.Family_background, 'Marital status', features.Marital_status],
    ['Cumulative GPA', `${features.CGPA.toFixed(2)} / 4.00`, 'Current semester', String(features.Current_semester)],
    ['Relationship status', features.Relationship_status, 'Active friend circle', features.friend_circle],
    ['Living arrangement', features.Living_style, 'Monthly living cost', formatLivingCost(features.Cost_without_study, features.Cost_currency)],
  ]

  const rowStart = y + 12.5
  const rowH = 13
  rows.forEach(([k1, v1, k2, v2], idx) => {
    const ry = rowStart + idx * rowH
    if (idx % 2 === 0) {
      doc.setFillColor(248, 250, 247)
    } else {
      doc.setFillColor(255, 255, 255)
    }
    doc.setDrawColor(235, 240, 235)
    doc.rect(margin + 5, ry, contentW - 10, rowH - 1, 'FD')

    doc.setFont('helvetica', 'normal')
    doc.setFontSize(7.2)
    doc.setTextColor(78, 96, 89)
    doc.text(k1, margin + 8, ry + 4.3)
    doc.text(k2, margin + contentW / 2 + 2, ry + 4.3)

    doc.setFont('helvetica', 'bold')
    doc.setFontSize(8.8)
    doc.setTextColor(20, 38, 33)
    doc.text(v1, margin + 8, ry + 9.5)
    doc.text(v2, margin + contentW / 2 + 2, ry + 9.5)
  })

  // 5. Responsible AI & Subgroup Caveats
  y = 222
  if (subgroupWarning) {
    doc.setFillColor(250, 245, 232)
    doc.setDrawColor(212, 170, 94)
  } else {
    doc.setFillColor(236, 240, 235)
    doc.setDrawColor(217, 224, 217)
  }
  doc.roundedRect(margin, y, contentW, 53, 3, 3, 'FD')

  doc.setFont('helvetica', 'bold')
  doc.setFontSize(7.5)
  doc.setTextColor(subgroupWarning ? 99 : 78, subgroupWarning ? 67 : 96, subgroupWarning ? 18 : 89)
  doc.text('RESPONSIBLE AI DISCLOSURES & SUBGROUP CAVEATS', margin + 6, y + 8)

  const disclaimerParts = [
    ...(subgroupWarning ? [subgroupWarning] : []),
    'Intended use & limitations: Scores are uncalibrated research estimates (holdout ROC-AUC 0.7346, PR-AUC 0.4795, Brier 0.1715) trained on observational survey records, never a medical diagnosis or administrative decision tool.',
    'Coarse-profile label overlap: In training data, 45.5% (311/684) of identical socio-demographic profiles contain both Yes and No outcomes due to unrecorded psychological factors.',
  ]

  doc.setFont('helvetica', 'normal')
  doc.setFontSize(7.8)
  doc.setTextColor(20, 38, 33)
  let cy = y + 14.5
  for (const part of disclaimerParts) {
    const wrapped = doc.splitTextToSize(part, contentW - 12)
    doc.text(wrapped, margin + 6, cy)
    cy += wrapped.length * 4.1 + 2
  }

  // 6. Footer
  doc.setDrawColor(217, 224, 217)
  doc.line(margin, 282, pageW - margin, 282)
  doc.setFont('helvetica', 'normal')
  doc.setFontSize(7.3)
  doc.setTextColor(78, 96, 89)
  doc.text('off the transcript. · Educational Machine Learning Research Showcase', margin, 287.5)
  doc.text('Generated client-side in memory · No inputs stored', pageW - margin, 287.5, { align: 'right' })

  doc.save('off-the-transcript-simulation-report.pdf')
}
