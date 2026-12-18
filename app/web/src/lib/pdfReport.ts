import { jsPDF } from 'jspdf'
import type { Lang } from '@/context/LanguageContext'
import type { PredictionPayload } from './api'
import { getBandCopy, getOutcomeSignal, getSubgroupWarningText } from './i18n'
import { modelObservatory } from './researchData'
import { formatScoreDisplay, type ValidatedScreeningPayload } from './scoring'

interface ReportInput {
  participantName: string
  universityName: string
  features: ValidatedScreeningPayload
  prediction: PredictionPayload
  lang?: Lang
}

// Midnight Cobalt tokens mapped to sRGB for vector PDF rendering (matches DESIGN.md)
const C_NAVY: [number, number, number] = [12, 20, 33] // #0C1421
const C_TEXT_SEC: [number, number, number] = [71, 85, 105] // #475569
const C_MUTED: [number, number, number] = [89, 105, 127] // #59697F
const C_BORDER: [number, number, number] = [226, 232, 240] // #E2E8F0
const C_SUBTLE: [number, number, number] = [248, 250, 252] // #F8FAFC
const C_COBALT: [number, number, number] = [37, 99, 235] // #2563EB
const C_COBALT_SOFT: [number, number, number] = [239, 246, 255] // #EFF6FF
const C_COBALT_BORDER: [number, number, number] = [191, 219, 254] // #BFDBFE
const C_COBALT_TEXT: [number, number, number] = [30, 64, 175] // #1E40AF

function cleanField(value: string, fallback: string, maxLen = 40): string {
  const s = value.replace(/\s+/g, ' ').trim()
  if (!s) return fallback
  return s.length > maxLen ? `${s.slice(0, maxLen - 3)}...` : s
}

function formatLivingCost(amount: number, currency: string, lang: Lang): string {
  const locale = lang === 'id' ? 'id-ID' : 'en-US'
  const formatted = Number.isInteger(amount)
    ? amount.toLocaleString(locale)
    : amount.toLocaleString(locale, { minimumFractionDigits: 2, maximumFractionDigits: 2 })
  return `${formatted} ${currency}`
}

function localizeCategorical(category: keyof ValidatedScreeningPayload, value: string, lang: Lang): string {
  if (lang !== 'id') return value
  const map: Partial<Record<keyof ValidatedScreeningPayload, Record<string, string>>> = {
    Gender: { Male: 'Laki-laki', Female: 'Perempuan' },
    Family_background: {
      'Lower Middle class': 'Menengah bawah',
      'Middle class': 'Menengah',
      'Rich class': 'Menengah atas',
    },
    Marital_status: {
      Unmarried: 'Belum menikah',
      Married: 'Menikah',
      Separated: 'Berpisah',
    },
    Relationship_status: {
      Single: 'Lajang',
      'In a Relationship': 'Menjalin Hubungan',
      Complicated: 'Rumit',
    },
    friend_circle: { Yes: 'Ya', No: 'Tidak' },
    Living_style: { Family: 'Bersama keluarga', Bachelor: 'Kos / Mandiri' },
  }
  return map[category]?.[value] ?? value
}

/**
 * Generate a compact 1-page A4 vector PDF purely in browser memory in the active UI language.
 */
export function downloadSimulationReportPdf({
  participantName,
  universityName,
  features,
  prediction,
  lang = 'en',
}: ReportInput): void {
  const doc = new jsPDF({ orientation: 'portrait', unit: 'mm', format: 'a4' })
  const isId = lang === 'id'
  const pageW = 210
  const margin = 16
  const contentW = pageW - margin * 2

  const bandKey = prediction.risk_band_key
  const bandCopy = getBandCopy(bandKey, lang)
  const signal = getOutcomeSignal(bandKey, prediction.probability, prediction.probability_percent, lang)
  const formatted = formatScoreDisplay(
    prediction.probability,
    prediction.probability_percent,
    bandKey,
    prediction.lower_cutoff_percent,
    prediction.elevated_cutoff_percent,
    lang,
  )
  const holdoutBand = modelObservatory.risk_bands.holdout.find((b) => b.band_key === bandKey)
  const subgroupWarning = getSubgroupWarningText(features.Relationship_status, lang)
  const nowStr = new Date().toISOString().slice(0, 16).replace('T', ' ') + ' UTC'

  // Crisp paper-white canvas with a restrained cobalt hairline accent
  doc.setFillColor(255, 255, 255)
  doc.rect(0, 0, pageW, 297, 'F')
  doc.setFillColor(...C_BORDER)
  doc.rect(margin, 12, contentW, 0.5, 'F')
  doc.setFillColor(...C_COBALT)
  doc.rect(margin, 12, 30, 0.9, 'F')

  // 1. Editorial Header
  doc.setFillColor(...C_COBALT)
  doc.circle(margin + 1.8, 20.3, 1.8, 'F')

  doc.setTextColor(...C_NAVY)
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(17)
  doc.text('off the transcript.', margin + 6, 22)

  doc.setFont('helvetica', 'normal')
  doc.setFontSize(8.5)
  doc.setTextColor(...C_TEXT_SEC)
  doc.text(
    isId
      ? 'Studi Sains Data Kesehatan Mental Mahasiswa · Ringkasan Simulasi'
      : 'Student Mental Health Data Science Study · Simulation Summary',
    margin,
    28.5,
  )

  const headerTag = isId ? 'EDUKATIF · NON-KLINIS' : 'EDUCATIONAL · NON-CLINICAL'
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(6.8)
  const tagW = doc.getTextWidth(headerTag) + 7
  doc.setFillColor(...C_COBALT_SOFT)
  doc.setDrawColor(...C_COBALT_BORDER)
  doc.roundedRect(pageW - margin - tagW, 16.5, tagW, 6.2, 1.5, 1.5, 'FD')
  doc.setTextColor(...C_COBALT_TEXT)
  doc.text(headerTag, pageW - margin - tagW / 2, 20.6, { align: 'center' })

  doc.setFont('helvetica', 'normal')
  doc.setFontSize(7.4)
  doc.setTextColor(...C_MUTED)
  doc.text(isId ? `Dibuat: ${nowStr}` : `Generated: ${nowStr}`, pageW - margin, 28.5, { align: 'right' })

  doc.setDrawColor(...C_BORDER)
  doc.line(margin, 33, pageW - margin, 33)

  // 2. Participant & Model Metadata Strip (single-layer subtle strip)
  let y = 37
  doc.setFillColor(...C_SUBTLE)
  doc.setDrawColor(...C_BORDER)
  doc.rect(margin, y, contentW, 16.5, 'FD')

  const notSpecified = isId ? 'Tidak dicantumkan' : 'Not specified'
  const metaCols: Array<{ label: string; value: string; x: number; align?: 'left' | 'right' }> = [
    {
      label: isId ? 'NAMA / LABEL PROFIL' : 'NAME / CASE LABEL',
      value: cleanField(participantName, notSpecified, 30),
      x: margin + 5,
    },
    {
      label: isId ? 'UNIVERSITAS / INSTITUSI' : 'UNIVERSITY / INSTITUTION',
      value: cleanField(universityName, notSpecified, 32),
      x: margin + 62,
    },
    {
      label: isId ? 'REFERENSI MODEL' : 'MODEL ARTIFACT',
      value: `Random Forest v${modelObservatory.version} (${isId ? 'Non-klinis' : 'Uncalibrated'})`,
      x: pageW - margin - 5,
      align: 'right',
    },
  ]

  for (const col of metaCols) {
    doc.setFont('helvetica', 'bold')
    doc.setFontSize(6.8)
    doc.setTextColor(...C_MUTED)
    doc.text(col.label, col.x, y + 5.8, { align: col.align ?? 'left' })
    doc.setFont('helvetica', 'bold')
    doc.setFontSize(8.8)
    doc.setTextColor(...C_NAVY)
    doc.text(col.value, col.x, y + 12.2, { align: col.align ?? 'left' })
  }

  // 3. Score Result & 3-Zone Spectrum (dynamic height)
  y = 59
  doc.setFont('helvetica', 'normal')
  doc.setFontSize(8.4)
  const guidanceLines = doc.splitTextToSize(bandCopy.description, contentW - 12) as string[]
  const precisionLines = formatted.precisionNote
    ? (doc.splitTextToSize(formatted.precisionNote, contentW - 12) as string[])
    : []

  const precisionBlockH = precisionLines.length > 0 ? precisionLines.length * 4 + 2 : 0
  const signalBlockH = 14
  const guidanceBlockH = guidanceLines.length * 4.1
  const obsPctStr = isId
    ? holdoutBand?.observed_yes_percent.toFixed(1).replace('.', ',')
    : holdoutBand?.observed_yes_percent.toFixed(1)
  const sharePctStr = isId
    ? holdoutBand?.share_percent.toFixed(1).replace('.', ',')
    : holdoutBand?.share_percent.toFixed(1)
  const holdoutLineText = holdoutBand
    ? isId
      ? `Kohort holdout di zona ini (n=893): ${holdoutBand.yes_count} / ${holdoutBand.n} (${obsPctStr}%) tercatat Depression=Yes (${sharePctStr}% dari holdout).`
      : `Holdout cohort in this band (n=893): ${holdoutBand.yes_count} / ${holdoutBand.n} (${obsPctStr}%) carried Depression=Yes (${sharePctStr}% of holdout).`
    : ''
  const holdoutLines = holdoutLineText ? (doc.splitTextToSize(holdoutLineText, contentW - 18) as string[]) : []
  const holdoutBlockH = holdoutLines.length > 0 ? holdoutLines.length * 3.9 + 5 : 0

  const scoreBoxH = 38 + precisionBlockH + signalBlockH + guidanceBlockH + holdoutBlockH + 6
  doc.setFillColor(255, 255, 255)
  doc.setDrawColor(...C_BORDER)
  doc.roundedRect(margin, y, contentW, scoreBoxH, 2.5, 2.5, 'FD')

  doc.setFont('helvetica', 'bold')
  doc.setFontSize(7.2)
  doc.setTextColor(...C_MUTED)
  doc.text(
    isId
      ? 'PERSENTASE PROBABILITAS & SINYAL MODEL (BELUM TERKALIBRASI)'
      : 'UNCALIBRATED PROBABILITY & MODEL SIGNAL',
    margin + 6,
    y + 7.5,
  )

  doc.setFont('helvetica', 'bold')
  doc.setFontSize(23)
  doc.setTextColor(...C_NAVY)
  doc.text(formatted.displayText, margin + 6, y + 17.5)

  const scoreW = doc.getTextWidth(formatted.displayText)
  if (prediction.probability != null) {
    doc.setFont('helvetica', 'normal')
    doc.setFontSize(9.2)
    doc.setTextColor(...C_MUTED)
    doc.text(`(p = ${prediction.probability.toFixed(4)})`, margin + 8.5 + scoreW, y + 17.5)
  }

  const pillStyle: Record<string, { bg: [number, number, number]; fg: [number, number, number]; border: [number, number, number] }> = {
    lower: { bg: [220, 252, 231], fg: [22, 101, 52], border: [134, 239, 172] },
    gray_zone: { bg: [254, 243, 199], fg: [146, 64, 14], border: [252, 211, 77] },
    elevated: { bg: [254, 226, 226], fg: [185, 28, 28], border: [252, 165, 165] },
  }
  const pillColors = pillStyle[bandKey]
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(7.8)
  const pillW = Math.max(44, doc.getTextWidth(bandCopy.title) + 10)
  doc.setFillColor(...pillColors.bg)
  doc.setDrawColor(...pillColors.border)
  doc.roundedRect(pageW - margin - 6 - pillW, y + 9.5, pillW, 8.2, 2, 2, 'FD')
  doc.setTextColor(...pillColors.fg)
  doc.text(bandCopy.title, pageW - margin - 6 - pillW / 2, y + 14.8, { align: 'center' })

  let innerY = y + 22
  if (precisionLines.length > 0) {
    doc.setFont('helvetica', 'normal')
    doc.setFontSize(7.8)
    doc.setTextColor(...C_TEXT_SEC)
    doc.text(precisionLines, margin + 6, innerY)
    innerY += precisionBlockH
  }

  // Clear 3-Zone Verdict & 0.29 Binary Reference Strip
  const signalBoxY = innerY
  doc.setFillColor(...C_SUBTLE)
  doc.rect(margin + 6, signalBoxY, contentW - 12, 12, 'F')

  doc.setFont('helvetica', 'bold')
  doc.setFontSize(6.6)
  doc.setTextColor(...C_MUTED)
  doc.text(isId ? 'KLASIFIKASI DEPRESI MODEL (3 ZONA)' : '3-ZONE DEPRESSION SIGNAL', margin + 9, signalBoxY + 4.3)
  doc.text(
    isId
      ? `REFERENSI CUTOFF BINER (@ ${signal.cutoffValue.toFixed(2).replace('.', ',')})`
      : `BINARY CUTOFF REF. (@ ${signal.cutoffValue.toFixed(2)})`,
    margin + contentW / 2 + 2,
    signalBoxY + 4.3,
  )

  doc.setFont('helvetica', 'bold')
  doc.setFontSize(8.2)
  doc.setTextColor(...C_NAVY)
  doc.text(signal.zoneVerdict, margin + 9, signalBoxY + 9.4)
  doc.text(signal.binaryVerdict, margin + contentW / 2 + 2, signalBoxY + 9.4)

  // 3-zone bar
  const barX = margin + 6
  const barY = signalBoxY + 15.5
  const barW = contentW - 12
  const barH = 3.8
  doc.setFillColor(13, 148, 136)
  doc.rect(barX, barY, barW * 0.2, barH, 'F')
  doc.setFillColor(180, 83, 9)
  doc.rect(barX + barW * 0.2, barY, barW * 0.15, barH, 'F')
  doc.setFillColor(185, 28, 28)
  doc.rect(barX + barW * 0.35, barY, barW * 0.65, barH, 'F')

  if (formatted.markerPercent != null) {
    const mx = barX + (barW * Math.max(0, Math.min(100, formatted.markerPercent))) / 100
    doc.setDrawColor(...C_NAVY)
    doc.setLineWidth(0.9)
    doc.line(mx, barY - 1.5, mx, barY + barH + 1.5)
    doc.setLineWidth(0.2)
  }

  doc.setFont('helvetica', 'normal')
  doc.setFontSize(6.9)
  doc.setTextColor(...C_MUTED)
  doc.text('0%', barX, barY + 7.5)
  doc.text(isId ? 'Rendah < 20%' : 'Lower < 20%', barX + barW * 0.1, barY + 7.5, { align: 'center' })
  doc.text(isId ? 'Abu-abu 20-<35%' : 'Gray 20 to <35%', barX + barW * 0.275, barY + 7.5, { align: 'center' })
  doc.text(isId ? 'Tinggi >= 35%' : 'Elevated >= 35%', barX + barW * 0.68, barY + 7.5, { align: 'center' })
  doc.text('100%', barX + barW, barY + 7.5, { align: 'right' })

  const descY = barY + 13
  doc.setFont('helvetica', 'normal')
  doc.setFontSize(8.4)
  doc.setTextColor(...C_NAVY)
  doc.text(guidanceLines, margin + 6, descY)

  if (holdoutLines.length > 0) {
    const holdoutY = descY + guidanceBlockH + 2
    const holdoutH = holdoutLines.length * 3.9 + 4
    doc.setFillColor(...C_SUBTLE)
    doc.rect(margin + 6, holdoutY, contentW - 12, holdoutH, 'F')
    doc.setFillColor(...C_COBALT)
    doc.rect(margin + 6, holdoutY, 1.1, holdoutH, 'F')
    doc.setFont('helvetica', 'normal')
    doc.setFontSize(7.6)
    doc.setTextColor(...C_TEXT_SEC)
    doc.text(holdoutLines, margin + 10, holdoutY + 4.8)
  }

  // 4. Submitted Context Inputs (Clean hairline 2-column table, no stacked boxes)
  y = y + scoreBoxH + 7
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(7.4)
  doc.setTextColor(...C_MUTED)
  doc.text(
    isId ? 'INPUT KONTEKS YANG DIUJI (10 PREDIKTOR)' : 'SUBMITTED CONTEXT INPUTS (10 PREDICTORS)',
    margin,
    y + 3,
  )

  const tableTop = y + 6
  const rows: Array<[string, string, string, string]> = [
    [
      isId ? 'Usia' : 'Age',
      `${features.Age} ${isId ? 'tahun' : 'years'}`,
      isId ? 'Jenis kelamin' : 'Gender',
      localizeCategorical('Gender', features.Gender, lang),
    ],
    [
      isId ? 'Ekonomi keluarga' : 'Family economic background',
      localizeCategorical('Family_background', features.Family_background, lang),
      isId ? 'Status pernikahan' : 'Marital status',
      localizeCategorical('Marital_status', features.Marital_status, lang),
    ],
    [
      isId ? 'IPK / CGPA Kumulatif' : 'Cumulative GPA',
      `${features.CGPA.toFixed(2)} / 4.00`,
      isId ? 'Semester saat ini' : 'Current semester',
      String(features.Current_semester),
    ],
    [
      isId ? 'Status hubungan' : 'Relationship status',
      localizeCategorical('Relationship_status', features.Relationship_status, lang),
      isId ? 'Lingkar pertemanan aktif' : 'Active friend circle',
      localizeCategorical('friend_circle', features.friend_circle, lang),
    ],
    [
      isId ? 'Pola tempat tinggal' : 'Living arrangement',
      localizeCategorical('Living_style', features.Living_style, lang),
      isId ? 'Biaya hidup bulanan' : 'Monthly living cost',
      formatLivingCost(features.Cost_without_study, features.Cost_currency, lang),
    ],
  ]

  const rowH = 11.5
  doc.setDrawColor(...C_BORDER)
  doc.line(margin, tableTop, pageW - margin, tableTop)

  rows.forEach(([k1, v1, k2, v2], idx) => {
    const ry = tableTop + idx * rowH
    if (idx % 2 === 0) {
      doc.setFillColor(...C_SUBTLE)
      doc.rect(margin, ry + 0.2, contentW, rowH - 0.2, 'F')
    }

    doc.setFont('helvetica', 'normal')
    doc.setFontSize(7.1)
    doc.setTextColor(...C_MUTED)
    doc.text(k1, margin + 4, ry + 4.1)
    doc.text(k2, margin + contentW / 2 + 4, ry + 4.1)

    doc.setFont('helvetica', 'bold')
    doc.setFontSize(8.8)
    doc.setTextColor(...C_NAVY)
    doc.text(v1, margin + 4, ry + 9.1)
    doc.text(v2, margin + contentW / 2 + 4, ry + 9.1)

    doc.setDrawColor(...C_BORDER)
    doc.line(margin, ry + rowH, pageW - margin, ry + rowH)
  })

  // Vertical center hairline separator inside table
  doc.setDrawColor(...C_BORDER)
  doc.line(margin + contentW / 2, tableTop, margin + contentW / 2, tableTop + rows.length * rowH)

  // 5. Responsible AI Disclosures & Subgroup Caveats (dynamic height)
  y = tableTop + rows.length * rowH + 7
  const disclaimerParts = [
    ...(subgroupWarning ? [subgroupWarning] : []),
    isId
      ? 'Batas penggunaan: Skor merupakan estimasi riset belum terkalibrasi (holdout ROC-AUC 0,7346, PR-AUC 0,4795, Brier 0,1715) dari survei observasional, bukan diagnosis klinis atau dasar keputusan administratif.'
      : 'Intended use & limits: Scores are uncalibrated research estimates (holdout ROC-AUC 0.7346, PR-AUC 0.4795, Brier 0.1715) trained on observational survey records, never a medical diagnosis or administrative decision tool.',
    isId
      ? 'Tumpang tindih label profil: 45,5% (311/684) profil sosio-demografis identik pada data latih memuat label Yes dan No sekaligus karena faktor psikologis personal tidak tercatat dalam survei.'
      : 'Coarse-profile label overlap: In training data, 45.5% (311/684) of identical socio-demographic profiles contain both Yes and No outcomes due to unrecorded psychological factors.',
  ]

  doc.setFont('helvetica', 'normal')
  doc.setFontSize(7.6)
  const wrappedBlocks = disclaimerParts.map((part) => doc.splitTextToSize(part, contentW - 14) as string[])
  const totalLines = wrappedBlocks.reduce((acc, lines) => acc + lines.length, 0)
  const caveatBoxH = 12 + totalLines * 3.85 + Math.max(0, wrappedBlocks.length - 1) * 1.8 + 3

  if (subgroupWarning) {
    doc.setFillColor(254, 243, 199)
    doc.setDrawColor(245, 158, 11)
  } else {
    doc.setFillColor(...C_SUBTLE)
    doc.setDrawColor(...C_BORDER)
  }
  doc.roundedRect(margin, y, contentW, caveatBoxH, 2, 2, 'FD')
  doc.setFillColor(subgroupWarning ? 180 : 27, subgroupWarning ? 83 : 48, subgroupWarning ? 9 : 75)
  doc.rect(margin, y, 1.3, caveatBoxH, 'F')

  doc.setFont('helvetica', 'bold')
  doc.setFontSize(7.3)
  doc.setTextColor(subgroupWarning ? 146 : 27, subgroupWarning ? 64 : 48, subgroupWarning ? 14 : 75)
  doc.text(
    isId ? 'BATASAN ETIKA AI & CATATAN SUBGRUP' : 'RESPONSIBLE AI DISCLOSURES & SUBGROUP CAVEATS',
    margin + 6,
    y + 6.8,
  )

  doc.setFont('helvetica', 'normal')
  doc.setFontSize(7.6)
  doc.setTextColor(...C_NAVY)
  let cy = y + 12.2
  for (const lines of wrappedBlocks) {
    doc.text(lines, margin + 6, cy)
    cy += lines.length * 3.85 + 1.8
  }

  // 6. Footer
  doc.setDrawColor(...C_BORDER)
  doc.line(margin, 281, pageW - margin, 281)
  doc.setFont('helvetica', 'normal')
  doc.setFontSize(7.2)
  doc.setTextColor(...C_MUTED)
  doc.text(
    isId
      ? 'off the transcript. · Showcase Riset Machine Learning Non-Klinis'
      : 'off the transcript. · Non-Clinical Machine Learning Research Showcase',
    margin,
    286,
  )
  doc.text(
    isId
      ? 'Dibuat lokal di memori browser · Tanpa penyimpanan data'
      : 'Generated in browser memory · Zero persistence',
    pageW - margin,
    286,
    { align: 'right' },
  )

  doc.save(
    isId ? 'off-the-transcript-ringkasan-simulasi.pdf' : 'off-the-transcript-simulation-report.pdf',
  )
}
