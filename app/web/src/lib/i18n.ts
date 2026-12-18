import type { Lang } from '@/context/LanguageContext'
import { modelObservatory } from './researchData'
import type { BandKey } from './scoring'

export function getOutcomeSignal(
  bandKey: BandKey,
  probability: number | null | undefined,
  probabilityPercent: number,
  lang: Lang,
): {
  zoneVerdict: string
  binaryVerdict: string
  aboveBinaryCutoff: boolean
  cutoffValue: number
} {
  const cutoffValue = modelObservatory.model_summary.frozen_threshold ?? 0.29
  const exactProb = probability != null ? probability : probabilityPercent / 100
  const aboveBinaryCutoff = exactProb >= cutoffValue
  const cutoffStr = lang === 'id' ? cutoffValue.toFixed(2).replace('.', ',') : cutoffValue.toFixed(2)

  if (lang === 'id') {
    const zoneVerdict =
      bandKey === 'lower'
        ? 'Tidak (Sinyal Rendah · Zona Depression=No)'
        : bandKey === 'gray_zone'
          ? 'Abu-abu / Belum Konklusif (Zona Tumpang Tindih)'
          : 'Ya (Sinyal Tinggi · Zona Depression=Yes)'
    const binaryVerdict = aboveBinaryCutoff
      ? `Depression=Yes (>= ${cutoffStr}, non-diagnostik)`
      : `Depression=No (< ${cutoffStr}, bukan jaminan bebas risiko)`
    return { zoneVerdict, binaryVerdict, aboveBinaryCutoff, cutoffValue }
  }

  const zoneVerdict =
    bandKey === 'lower'
      ? 'No (Lower Signal · Depression=No band)'
      : bandKey === 'gray_zone'
        ? 'Uncertain / Gray Zone (Overlap band)'
        : 'Yes (Elevated Signal · Depression=Yes band)'
  const binaryVerdict = aboveBinaryCutoff
    ? `Depression=Yes (>= ${cutoffStr}, non-diagnostic)`
    : `Depression=No (< ${cutoffStr}, not risk-free)`
  return { zoneVerdict, binaryVerdict, aboveBinaryCutoff, cutoffValue }
}

export function getBandCopy(bandKey: BandKey, lang: Lang): { title: string; shortLabel: string; description: string } {
  if (lang === 'id') {
    if (bandKey === 'lower') {
      return {
        title: 'Zona Skor Rendah (< 0,20)',
        shortLabel: 'Rendah (< 0,20)',
        description:
          'Skor model berada di bawah 0,20. Pada data holdout (n=893), 9,8% catatan di zona ini tetap tercatat Depression=Yes. Skor rendah tidak pernah menjamin bebas dari distress.',
      }
    }
    if (bandKey === 'gray_zone') {
      return {
        title: 'Zona Abu-abu Ketidakpastian (0,20–<0,35)',
        shortLabel: 'Abu-abu (0,20–<0,35)',
        description:
          'Skor mendekati baseline survei 26,9% di mana profil sosio-demografis saling tumpang tindih: 45,5% profil berulang di data latih memuat label Yes dan No sekaligus. Zona ini memerlukan konteks manusia.',
      }
    }
    return {
      title: 'Zona Skor Tinggi (>= 0,35)',
      shortLabel: 'Tinggi (>= 0,35)',
      description:
        'Skor model >= 0,35, selaras dengan prevalensi tercatat lebih tinggi (46,6% pada holdout). Ini mencerminkan asosiasi statistik data survei observasional, bukan diagnosis depresi klinis.',
    }
  }

  if (bandKey === 'lower') {
    return {
      title: 'Lower Score Band (< 0.20)',
      shortLabel: 'Lower (< 0.20)',
      description:
        'Model score falls below 0.20. In the untouched holdout split (n=893), 9.8% of records in this band still carried a recorded Depression=Yes outcome. A lower score is never a guarantee of absence of distress.',
    }
  }
  if (bandKey === 'gray_zone') {
    return {
      title: 'Gray Uncertainty Band (0.20 to < 0.35)',
      shortLabel: 'Gray (0.20 to < 0.35)',
      description:
        'Model score falls near the 26.9% survey baseline where socio-demographic profiles heavily overlap: 45.5% of repeated profiles in training data contain both Yes and No outcomes. Score ambiguity calls for human context rather than binary labeling.',
    }
  }
  return {
    title: 'Elevated Score Band (>= 0.35)',
    shortLabel: 'Elevated (>= 0.35)',
    description:
      'Model score is at or above 0.35, aligning with higher recorded survey prevalence (46.6% on holdout). This reflects statistical association in observational survey data, not a clinical depression diagnosis.',
  }
}

export function getSubgroupWarningText(relationshipStatus: string, lang: Lang): string | null {
  if (relationshipStatus !== 'In a Relationship') return null
  if (lang === 'id') {
    return (
      "Keterbatasan reliabilitas subgrup: Untuk mahasiswa berstatus 'Menjalin Hubungan', model biner hanya " +
      'mendeteksi 2 dari 33 kasus positif pada data holdout (recall 6,1%) dan 0,0% OOF recall jika disertai ' +
      'status lingkar pertemanan tertentu. Skor di zona rendah tidak dapat dianggap bebas risiko.'
    )
  }
  return (
    "Subgroup reliability limitation: For 'In a Relationship' students, the binary model missed 31 of 33 positive " +
    'holdout cases (6.1% recall) and recorded 0.0% OOF sensitivity across joint friend-circle strata. Never treat a ' +
    'lower score here as an absence of distress.'
  )
}

export function getPipelineStages(lang: Lang) {
  if (lang === 'id') {
    return [
      {
        step: '01 · NB 00',
        title: 'Audit data & split 80/20',
        detail: 'Mengunci split terstratifikasi 3.571 train / 893 holdout serta mengecualikan Health_condition & Home_division.',
      },
      {
        step: '02 · NB 01',
        title: 'EDA train-only & GLM',
        detail: 'Menghitung Wilson 95% CI, adjusted odds ratios HC3, dan uji interaksi LRT terkoreksi Holm-Bonferroni.',
      },
      {
        step: '03 · NB 02–03',
        title: 'Benchmark CV & tuning',
        detail: 'Mengevaluasi 8 keluarga model via repeated & 5x3 nested CV; mengunci Random Forest & 3 zona skor.',
      },
      {
        step: '04 · NB 04',
        title: 'Explainability & fairness',
        detail: 'Menjalankan permutation importance, TreeSHAP (n=1.000), serta audit sensitivitas subgrup 1-way / 2-way.',
      },
      {
        step: '05 · NB 05',
        title: 'Clustering tanpa supervisi',
        detail: 'Membandingkan 9 algoritma clustering di ruang Euclidean dan Gower (terpilih KMeans k=3).',
      },
      {
        step: '06 · Artifacts',
        title: 'Model frozen & ekspor JSON',
        detail: 'Menyimpan models/frozen_rf_pipeline.joblib dan file JSON agregat untuk penyajian deterministik.',
      },
      {
        step: '07 · Hybrid Web',
        title: 'Delivery Cloudflare + Render',
        detail: 'Menyajikan riset statis secara global via Cloudflare Pages dan inferensi ML on-demand via FastAPI.',
      },
    ]
  }
  return [
    { step: '01 · NB 00', title: 'Data audit & 80/20 split', detail: 'Locks 3,571 train / 893 holdout stratified split and excludes Health_condition & Home_division.' },
    { step: '02 · NB 01', title: 'Train-only EDA & GLM', detail: 'Computes Wilson 95% CIs, HC3 adjusted odds ratios, and Holm-Bonferroni interaction LRTs.' },
    { step: '03 · NB 02–03', title: 'CV benchmark & tuning', detail: 'Evaluates 8 supervised families via repeated & 5x3 nested CV; locks Random Forest & 3 score bands.' },
    { step: '04 · NB 04', title: 'Explainability & fairness', detail: 'Runs permutation importance, TreeSHAP (n=1,000), and 1-way / 2-way subgroup sensitivity audits.' },
    { step: '05 · NB 05', title: 'Unsupervised clustering', detail: 'Benchmarks 9 clustering algorithms across Euclidean and Gower spaces (selected KMeans k=3).' },
    { step: '06 · Artifacts', title: 'Frozen model & JSON exports', detail: 'Persists models/frozen_rf_pipeline.joblib and aggregate-only JSON files for deterministic delivery.' },
    { step: '07 · Hybrid Web', title: 'Cloudflare + Render delivery', detail: 'Serves static research bundles globally via Cloudflare Pages and on-demand ML scoring via FastAPI.' },
  ]
}
