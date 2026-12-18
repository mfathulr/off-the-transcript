export type BandKey = 'lower' | 'gray_zone' | 'elevated'

export type SupportedCurrency = 'BDT' | 'IDR' | 'USD' | 'EUR' | 'GBP' | 'MYR' | 'SGD' | 'INR'

export interface CurrencyOption {
  code: SupportedCurrency
  label: string
}

export const CURRENCY_OPTIONS: CurrencyOption[] = [
  { code: 'IDR', label: 'IDR · Indonesian Rupiah' },
  { code: 'BDT', label: 'BDT · Bangladeshi Taka' },
  { code: 'USD', label: 'USD · US Dollar' },
  { code: 'EUR', label: 'EUR · Euro' },
  { code: 'GBP', label: 'GBP · British Pound' },
  { code: 'MYR', label: 'MYR · Malaysian Ringgit' },
  { code: 'SGD', label: 'SGD · Singapore Dollar' },
  { code: 'INR', label: 'INR · Indian Rupee' },
]

export interface ScreeningFormValues {
  Age: string
  Gender: string
  Family_background: string
  Marital_status: string
  CGPA: string
  Current_semester: string
  Relationship_status: string
  friend_circle: string
  Living_style: string
  Cost_currency: string
  Cost_without_study: string
}

export interface ValidatedScreeningPayload {
  Gender: 'Female' | 'Male'
  Age: number
  Family_background: 'Lower Middle class' | 'Middle class' | 'Rich class'
  Relationship_status: 'Single' | 'In a Relationship' | 'Complicated'
  Marital_status: 'Unmarried' | 'Married' | 'Separated'
  Living_style: 'Bachelor' | 'Family'
  Current_semester: number
  CGPA: number
  friend_circle: 'Yes' | 'No'
  Cost_currency: SupportedCurrency
  Cost_without_study: number
}

export const EMPTY_SCREENING_FORM: ScreeningFormValues = {
  Age: '',
  Gender: '',
  Family_background: '',
  Marital_status: '',
  CGPA: '',
  Current_semester: '',
  Relationship_status: '',
  friend_circle: '',
  Living_style: '',
  Cost_currency: '',
  Cost_without_study: '',
}

export const COMPARISON_BASELINE_FORM: ScreeningFormValues = {
  Age: '22',
  Gender: 'Male',
  Family_background: 'Middle class',
  Marital_status: 'Unmarried',
  CGPA: '3.45',
  Current_semester: '5',
  Relationship_status: 'Single',
  friend_circle: 'Yes',
  Living_style: 'Family',
  Cost_currency: 'IDR',
  Cost_without_study: '1300000',
}

export const COMPARISON_MODIFIED_FORM: ScreeningFormValues = {
  ...COMPARISON_BASELINE_FORM,
  CGPA: '2.90',
  friend_circle: 'No',
}

const ALLOWED_SETS = {
  Gender: ['Female', 'Male'],
  Family_background: ['Lower Middle class', 'Middle class', 'Rich class'],
  Marital_status: ['Unmarried', 'Married', 'Separated'],
  Relationship_status: ['Single', 'In a Relationship', 'Complicated'],
  friend_circle: ['Yes', 'No'],
  Living_style: ['Bachelor', 'Family'],
  Cost_currency: CURRENCY_OPTIONS.map((c) => c.code),
} as const

export function validateScreeningForm(
  raw: ScreeningFormValues,
): { payload: ValidatedScreeningPayload | null; error: string | null } {
  const requiredFields: Array<[keyof ScreeningFormValues, string]> = [
    ['Age', 'Age (years)'],
    ['Gender', 'Gender'],
    ['Family_background', 'Family economic background'],
    ['Marital_status', 'Marital status'],
    ['CGPA', 'Cumulative GPA'],
    ['Current_semester', 'Current semester'],
    ['Relationship_status', 'Relationship status'],
    ['friend_circle', 'Active friend circle'],
    ['Living_style', 'Living arrangement'],
    ['Cost_currency', 'Currency'],
    ['Cost_without_study', 'Monthly living cost'],
  ]

  for (const [key, label] of requiredFields) {
    if (!raw[key] || !raw[key].trim()) {
      return { payload: null, error: `${label} is required.` }
    }
  }

  for (const [key, allowed] of Object.entries(ALLOWED_SETS)) {
    const val = raw[key as keyof ScreeningFormValues]
    if (!(allowed as readonly string[]).includes(val)) {
      return { payload: null, error: `${key} must be one of: ${allowed.join(', ')}.` }
    }
  }

  const age = Number(raw.Age)
  const semester = Number(raw.Current_semester)
  const cgpa = Number(raw.CGPA)
  const cost = Number(raw.Cost_without_study)

  if (!Number.isFinite(age) || !Number.isInteger(age) || age < 15 || age > 100) {
    return { payload: null, error: 'Age must be a whole number between 15 and 100.' }
  }
  if (!Number.isFinite(semester) || !Number.isInteger(semester) || semester < 0 || semester > 13) {
    return { payload: null, error: 'Current semester must be a whole number between 0 and 13.' }
  }
  if (!Number.isFinite(cgpa) || cgpa < 0 || cgpa > 4) {
    return { payload: null, error: 'Cumulative GPA must be between 0.00 and 4.00.' }
  }
  if (!Number.isFinite(cost) || cost < 0) {
    return { payload: null, error: 'Monthly living cost must be 0 or greater.' }
  }

  return {
    error: null,
    payload: {
      Gender: raw.Gender as ValidatedScreeningPayload['Gender'],
      Age: age,
      Family_background: raw.Family_background as ValidatedScreeningPayload['Family_background'],
      Relationship_status: raw.Relationship_status as ValidatedScreeningPayload['Relationship_status'],
      Marital_status: raw.Marital_status as ValidatedScreeningPayload['Marital_status'],
      Living_style: raw.Living_style as ValidatedScreeningPayload['Living_style'],
      Current_semester: semester,
      CGPA: Math.round(cgpa * 100) / 100,
      friend_circle: raw.friend_circle as ValidatedScreeningPayload['friend_circle'],
      Cost_currency: raw.Cost_currency as SupportedCurrency,
      Cost_without_study: Math.round(cost * 100) / 100,
    },
  }
}

export interface FormattedScore {
  displayText: string
  markerPercent: number | null
  precisionNote: string | null
}

/**
 * Threshold-aware score formatting preserving backend authoritative bands (< 0.20, 0.20 to < 0.35, >= 0.35).
 */
export function formatScoreDisplay(
  probability: number | null | undefined,
  probabilityPercent: number,
  bandKey: BandKey,
  lowerCutoffPercent = 20.0,
  elevatedCutoffPercent = 35.0,
  lang: 'en' | 'id' = 'en',
): FormattedScore {
  const exactPct = probability != null ? probability * 100 : probabilityPercent
  const isId = lang === 'id'

  if (bandKey === 'lower' && Number(exactPct.toFixed(1)) >= lowerCutoffPercent) {
    if (exactPct < lowerCutoffPercent) {
      return {
        displayText: `${exactPct.toFixed(2)}%`,
        markerPercent: exactPct,
        precisionNote: isId
          ? `Tepat di bawah batas zona Rendah ${lowerCutoffPercent.toFixed(1)}%.`
          : `Just below the ${lowerCutoffPercent.toFixed(1)}% Lower cutoff.`,
      }
    }
    return {
      displayText: isId
        ? `< ${lowerCutoffPercent.toFixed(1)}% (dekat batas)`
        : `< ${lowerCutoffPercent.toFixed(1)}% (near boundary)`,
      markerPercent: null,
      precisionNote: isId
        ? 'Skor API dibulatkan ke 20,0% namun tetap di bawah batas ketat 0,20.'
        : 'API score rounded to 20.0% while remaining below the strict 0.20 boundary.',
    }
  }

  if (bandKey === 'gray_zone' && Number(exactPct.toFixed(1)) >= elevatedCutoffPercent) {
    if (exactPct < elevatedCutoffPercent) {
      return {
        displayText: `${exactPct.toFixed(2)}%`,
        markerPercent: exactPct,
        precisionNote: isId
          ? `Tepat di bawah batas zona Tinggi ${elevatedCutoffPercent.toFixed(1)}%.`
          : `Just below the ${elevatedCutoffPercent.toFixed(1)}% Elevated cutoff.`,
      }
    }
    return {
      displayText: isId
        ? `< ${elevatedCutoffPercent.toFixed(1)}% (dekat batas)`
        : `< ${elevatedCutoffPercent.toFixed(1)}% (near boundary)`,
      markerPercent: null,
      precisionNote: isId
        ? 'Skor API dibulatkan ke 35,0% namun tetap di bawah batas ketat 0,35.'
        : 'API score rounded to 35.0% while remaining below the strict 0.35 boundary.',
    }
  }

  return {
    displayText: `${probabilityPercent.toFixed(1)}%`,
    markerPercent: Math.max(0, Math.min(100, exactPct)),
    precisionNote: null,
  }
}

export const BAND_META: Record<
  BandKey,
  { title: string; shortLabel: string; description: string; colorVar: string; pillBgVar: string; pillTextVar: string; pillBorderVar: string }
> = {
  lower: {
    title: 'Lower Score Band (< 0.20)',
    shortLabel: 'Lower (< 0.20)',
    description:
      'Model score falls below 0.20. In the untouched holdout split (n=893), 9.8% of records in this band still carried a recorded Depression=Yes outcome. A lower score is never a guarantee of absence of distress.',
    colorVar: 'var(--band-lower)',
    pillBgVar: 'var(--success-soft)',
    pillTextVar: 'var(--success)',
    pillBorderVar: 'var(--success)',
  },
  gray_zone: {
    title: 'Gray Uncertainty Band (0.20 to < 0.35)',
    shortLabel: 'Gray (0.20 to < 0.35)',
    description:
      'Model score falls near the 26.9% survey baseline where socio-demographic profiles heavily overlap: 45.5% of repeated profiles in training data contain both Yes and No outcomes. Score ambiguity calls for human context rather than binary labeling.',
    colorVar: 'var(--band-gray)',
    pillBgVar: 'var(--warning-soft)',
    pillTextVar: 'var(--warning)',
    pillBorderVar: 'var(--warning)',
  },
  elevated: {
    title: 'Elevated Score Band (>= 0.35)',
    shortLabel: 'Elevated (>= 0.35)',
    description:
      'Model score is at or above 0.35, aligning with higher recorded survey prevalence (46.6% on holdout). This reflects statistical association in observational survey data, not a clinical depression diagnosis.',
    colorVar: 'var(--band-elevated)',
    pillBgVar: 'var(--danger-soft)',
    pillTextVar: 'var(--danger)',
    pillBorderVar: 'var(--danger)',
  },
}

export function getSubgroupWarning(relationshipStatus: string): string | null {
  if (relationshipStatus === 'In a Relationship') {
    return (
      "Subgroup reliability limitation: For 'In a Relationship' students, the binary model missed 31 of 33 positive " +
      'holdout cases at the 0.29 reference threshold (6.1% sensitivity; 0/74 in OOF when friend circle = Yes). ' +
      'Do not interpret a lower score in this stratum as evidence of low distress.'
    )
  }
  if (relationshipStatus === 'Complicated') {
    return (
      "Subgroup sample limitation: 'Complicated' has a relatively small training sample (n=165, 4.3% OOF sensitivity @ 0.29), " +
      'meaning score estimates carry wider statistical uncertainty.'
    )
  }
  return null
}
