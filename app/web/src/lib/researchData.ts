import rawObservatory from '@research-data/observatory.json'
import rawManifest from '@research-data/manifest.json'

export interface MetricsSummary {
  average_precision: number
  roc_auc: number
  brier_score: number
  brier_skill_score: number
  log_loss: number
}

export interface CandidateCvEntry {
  family: string
  procedure: string
  within_repeat_pooled: Array<{ repeat: number } & MetricsSummary>
  mean_across_repeats: MetricsSummary
  outer_fold_ap_sd: number
  train_validation_ap_gap_mean: number
  mean_selection_and_fit_seconds: number
  complexity_example: Record<string, unknown>
}

export interface FeatureAblationRow {
  family: string
  representation: string
  mean_outer_fold_ap: number
  mean_outer_fold_brier: number
}

export interface CalibrationReliabilityPoint {
  bin: number
  mean_probability: number
  observed_rate: number
  observed_rate_ci_95: [number, number]
  n: number
  positive_n: number
}

export interface SubgroupRow {
  group_feature: string
  group: string
  n: number
  positive_n: number
  negative_n: number
  prevalence: number
  observed_rate_ci_95: [number, number]
  mean_predicted_probability: number
  brier_score: number
  average_precision: number
  roc_auc: number
  sensitivity: number
  sensitivity_ci_95: [number, number]
  specificity: number
  specificity_ci_95: [number, number]
  false_negative: number
  false_positive: number
}

export interface DescriptiveBandRow {
  band: string
  n: number
  fraction: number
  positive_n: number
  observed_rate: number
  observed_rate_ci_95: [number, number]
  mean_probability: number
  calibration_discrepancy: number
  relationship_composition: Record<string, number>
  suppressed_relationship_cells: number
}

export interface EdaCountRow {
  row: string
  col: string
  n: number
  yes_n: number
  yes_rate_percent: number
  wilson_95_percent: string
}

export interface InteractionTestRow {
  pair: string
  likelihood_ratio: number
  holm_p: number
}

export interface CanonicalObservatory {
  schema_version: string
  title: string
  model_version: string
  research_scope: {
    outcome: string
    development_n: number
    development_positive_n: number
    historical_holdout_n: number
    historical_holdout_used_in_v2_development: boolean
    predictors: string[]
    excluded_predictors: string[]
    study_adaptation: string
  }
  data_quality: {
    source_rows: number
    development_rows: number
    missing_values: number
    exact_duplicate_rows: number
    boundary_flagged_development_rows: number
    coarse_profile_overlap: {
      mixed_label_profiles: number
      repeated_profiles: number
      interpretation: string
    }
  }
  statistical_eda: {
    scope: string
    relationship_gender_counts: EdaCountRow[]
    cgpa_friend_counts: EdaCountRow[]
    interaction_tests: InteractionTestRow[]
    caution: string
  }
  feature_ablation: {
    source_phase: string
    estimand: string
    rows: FeatureAblationRow[]
  }
  repeated_nested_cv: {
    source_phase: string
    outer_repeats: number
    outer_folds: number
    inner_folds: number
    candidates: CandidateCvEntry[]
    complete_procedure: {
      procedure: string
      within_repeat_pooled: Array<{ repeat: number } & MetricsSummary>
      mean_across_repeats: MetricsSummary
      outer_fold_ap_sd: number
      train_validation_ap_gap_mean: number
      family_selection_counts: Record<string, number>
      calibration_selection_counts: Record<string, number>
    }
    uncertainty: string
  }
  historical_v1_holdout: {
    source_phase: string
    n: number
    average_precision: number
    roc_auc: number
    brier_score: number
    log_loss: number
    interpretation: string
  }
  calibration: {
    source_phase: string
    mean_within_repeat_pooled: Record<
      string,
      Record<'native' | 'sigmoid' | 'isotonic', { average_precision: number; brier_score: number; log_loss: number }>
    >
    reliability_repeat_0: Record<string, CalibrationReliabilityPoint[]>
    reliability_note: string
  }
  learning_curve: {
    source_phase: string
    candidate: string
    fold_identity: string
    rows: Array<{
      fraction: number
      n_train: number
      train_ap: number
      validation_ap: number
    }>
    scope: string
    interpretation: string
  }
  regularization_context: {
    source_phase: string
    rf_sweep: Array<{
      config: string
      train_pr_auc: number
      val_pr_auc: number
      pr_auc_gap: number
      val_roc_auc: number
    }>
  }
  explainability: {
    source_phase: string
    rf_permutation: {
      scope: string
      rows: Array<{
        feature: string
        ap_drop_mean: number
        ap_drop_fold_sd: number
        brier_increase_mean: number
        top_three_repeats: number | null
      }>
      single_feature_rank_by_repeat: Record<string, string[]>
    }
    ebm_reference: {
      scope: string
      representative_functions: Array<{
        term: string
        representative_points: Array<{ level_or_interval: string; centered_log_odds_effect: number }>
        sampling_note?: string
      }>
    }
  }
  subgroup_limitations: {
    source_phase: string
    rows: SubgroupRow[]
    relationship_dependency: {
      rf_candidate_in_relationship_n: number
      positive_n: number
      sensitivity_at_descriptive_0_5: number
      sensitivity_numerator: number
      sensitivity_denominator: number
      repeat_count_same_result: number
    }
    zero_positive_intersection: {
      group: string
      n: number
      positive_n: number
      within_group_ap: number | null
      within_group_roc_auc: number | null
      sensitivity: number | null
      warning: string
    }
  }
  descriptive_bands: {
    source_phase: string
    boundaries: number[]
    repeats: Array<{
      repeat: number
      rows: DescriptiveBandRow[]
    }>
    interpretation: string
  }
  clustering_context: {
    source_phase: string
    selected_k: number
    k_diagnostics: Array<{
      k: number
      silhouette_score: number
      subsample_ari_mean: number
      subsample_ari_std: number
      calinski_harabasz: number
    }>
    clusters: Array<{
      cluster: number
      n: number
      yes_count: number
      yes_rate_percent: number
      wilson_95_percent: string
    }>
    interpretation: string
  }
  final_research_model: {
    source_phase: string
    family: string
    calibration: string
    parameters: Record<string, string | number>
    training_n: number
    model_artifact_sha256: string
    archived_phase04_pipeline_sha256: string
    config_sha256: string
    split_registry_identity: string
    evaluated_on_historical_holdout: boolean
    performance_claim: string
  }
  external_validation: {
    status: string
    required: string
  }
  intended_use: {
    allowed: string
    prohibited: string[]
  }
  sources: Record<string, { path?: string; git_ref?: string; sha256: string }>
}

export interface CanonicalManifest {
  schema_version: string
  export_path: string
  export_sha256: string
  files: Record<string, string>
  source_code: Record<string, string>
  baseline_files_verified: number
  final_model_sha256: string
  holdout_evaluated_in_v2: boolean
}

export const observatory = rawObservatory as unknown as CanonicalObservatory
export const researchManifest = rawManifest as unknown as CanonicalManifest

export interface SyntheticExample {
  id: string
  name: string
  subtitle: string
  context: Record<string, string>
  features: Record<string, string | number>
  probability: number
  probabilityPercent: number
  descriptiveRangeKey: 'lower' | 'middle' | 'elevated'
  descriptiveRangeLabel: string
  subgroupWarning: string | null
}

export const SYNTHETIC_EXAMPLES: SyntheticExample[] = [
  {
    id: 'danu_lower_single',
    name: 'Example A — Danu (Synthetic)',
    subtitle: 'Single, living with family, CGPA 3.85, active friend circle',
    context: {
      Academic: 'Semester 8 · CGPA 3.85',
      Social: 'Single · Active friend circle',
      Living: 'Living with family · 5,000 BDT/mo',
    },
    features: {
      Gender: 'Male',
      Age: 24,
      Family_background: 'Rich class',
      Relationship_status: 'Single',
      Marital_status: 'Unmarried',
      Living_style: 'Family',
      Current_semester: 8,
      CGPA: 3.85,
      friend_circle: 'Yes',
      Cost_without_study: 5000,
    },
    probability: 0.1709,
    probabilityPercent: 17.1,
    descriptiveRangeKey: 'lower',
    descriptiveRangeLabel: 'Descriptive Range < 0.20 (< 20%)',
    subgroupWarning: null,
  },
  {
    id: 'maya_middle_band',
    name: 'Example B — Maya (Synthetic)',
    subtitle: 'Single, living with family, CGPA 3.55, middle-income background',
    context: {
      Academic: 'Semester 4 · CGPA 3.55',
      Social: 'Single · Active friend circle',
      Living: 'Living with family · 8,000 BDT/mo',
    },
    features: {
      Gender: 'Male',
      Age: 21,
      Family_background: 'Middle class',
      Relationship_status: 'Single',
      Marital_status: 'Unmarried',
      Living_style: 'Family',
      Current_semester: 4,
      CGPA: 3.55,
      friend_circle: 'Yes',
      Cost_without_study: 8000,
    },
    probability: 0.3066,
    probabilityPercent: 30.7,
    descriptiveRangeKey: 'middle',
    descriptiveRangeLabel: 'Descriptive Range 0.20–0.35 (20%–35%)',
    subgroupWarning: null,
  },
  {
    id: 'sari_elevated_band',
    name: 'Example C — Sari (Synthetic)',
    subtitle: 'Single, bachelor housing, CGPA 2.75, no close friend circle',
    context: {
      Academic: 'Semester 5 · CGPA 2.75',
      Social: 'Single · No close friend circle',
      Living: 'Bachelor housing · 15,000 BDT/mo',
    },
    features: {
      Gender: 'Female',
      Age: 22,
      Family_background: 'Lower Middle class',
      Relationship_status: 'Single',
      Marital_status: 'Unmarried',
      Living_style: 'Bachelor',
      Current_semester: 5,
      CGPA: 2.75,
      friend_circle: 'No',
      Cost_without_study: 15000,
    },
    probability: 0.6973,
    probabilityPercent: 69.7,
    descriptiveRangeKey: 'elevated',
    descriptiveRangeLabel: 'Descriptive Range >= 0.35 (>= 35%)',
    subgroupWarning: null,
  },
  {
    id: 'amira_in_relationship',
    name: 'Example D — Amira (Synthetic · Subgroup Limitation)',
    subtitle: 'In a Relationship, living with family, CGPA 3.40, active friend circle',
    context: {
      Academic: 'Semester 4 · CGPA 3.40',
      Social: 'In a Relationship · Active friend circle',
      Living: 'Living with family · 9,000 BDT/mo',
    },
    features: {
      Gender: 'Female',
      Age: 21,
      Family_background: 'Middle class',
      Relationship_status: 'In a Relationship',
      Marital_status: 'Unmarried',
      Living_style: 'Family',
      Current_semester: 4,
      CGPA: 3.4,
      friend_circle: 'Yes',
      Cost_without_study: 9000,
    },
    probability: 0.0994,
    probabilityPercent: 9.9,
    descriptiveRangeKey: 'lower',
    descriptiveRangeLabel: 'Descriptive Range < 0.20 (< 20%)',
    subgroupWarning:
      'Principal subgroup limitation: Among 134 observations with a positive survey label in the In a Relationship subgroup, Random Forest identified 0 at the fixed descriptive threshold of 0.50 in each repeat (0/134 across all 3 repeats). Low model output in this subgroup reflects model behavior and must not be interpreted as absence of distress.',
  },
]

const FEATURE_LABELS: Record<string, string> = {
  Relationship_status: 'Relationship status',
  CGPA: 'CGPA',
  friend_circle: 'Friend circle',
  Cost_without_study: 'Monthly living cost (BDT)',
  Age: 'Age',
  Current_semester: 'Current semester',
  Family_background: 'Family background',
  Living_style: 'Living style',
  Gender: 'Gender',
  Marital_status: 'Marital status',
  group_social: 'Social group (Relationship + Friend circle)',
  group_academic: 'Academic group (CGPA + Semester)',
  group_demographic: 'Demographic group (Gender + Age + Family)',
  group_living: 'Living group (Living style + Cost)',
}

const FAMILY_LABELS: Record<string, string> = {
  rf_regularized: 'Regularized Random Forest',
  xgboost: 'XGBoost',
  spline_logistic_combined: 'Spline Logistic + Interactions',
  ebm_additive: 'EBM (Additive)',
  spline_logistic: 'Spline Logistic (Main Effects)',
  dummy: 'Prior Baseline (Dummy)',
}

export function humanizeFeatureName(raw: string): string {
  return FEATURE_LABELS[raw] ?? raw.replaceAll('_', ' ')
}

export function humanizeFamilyName(raw: string): string {
  return FAMILY_LABELS[raw] ?? raw.replaceAll('_', ' ')
}
