import rawEda from '@research-data/eda_aggregates.json'
import rawObservatory from '@research-data/model_observatory.json'

export interface DistributionPoint {
  label: string
  value: number
  count: number
  yes_count: number
  yes_rate_percent: number
  wilson_95_percent: string
}

export interface Distribution {
  key: string
  title: string
  description: string
  unit: string
  points: DistributionPoint[]
}

export interface InteractionCell {
  row: string
  col: string
  n: number
  yes_n: number
  yes_rate_percent: number
  wilson_95_percent: string
}

export interface InteractionMatrix {
  title: string
  description: string
  rows: InteractionCell[]
}

export interface OddsRatioTerm {
  term: string
  adjusted_odds_ratio: number
  ci_95_low: number
  ci_95_high: number
  p_value_robust: number
}

export interface InteractionLRT {
  interaction_pair: string
  dof: number
  likelihood_ratio: number
  p_value_holm: number
  supported_at_0_05: boolean
}

export interface KeyFinding {
  id: string
  kicker: string
  title: string
  summary: string
}

export interface EdaAggregates {
  version: string
  generated_from: string
  source_file: string
  source_sha256: string
  scope: string
  caveats: string[]
  dataset_overview: {
    full_rows: number
    train_rows: number
    test_rows: number
    train_yes_count: number
    train_no_count: number
    train_yes_rate_percent: number
    modeling_features_count: number
    excluded_features: string[]
    boundary_flagged_train_rows: number
  }
  distributions: Distribution[]
  interactions: Record<string, InteractionMatrix>
  adjusted_odds_ratios: OddsRatioTerm[]
  interaction_lrt: InteractionLRT[]
  key_findings: KeyFinding[]
}

export interface RiskBandRow {
  band_key: 'lower' | 'gray_zone' | 'elevated'
  risk_band: string
  n: number
  share_percent: number
  yes_count: number
  observed_yes_percent: number
  mean_predicted_percent: number
}

export interface RepeatedCvRow {
  model: string
  cv_splits: number
  average_precision: number
  average_precision_std: number
  roc_auc: number
  roc_auc_std: number
  brier_score: number
}

export interface NestedCvRow {
  model: string
  cv_splits: number
  average_precision: number
  average_precision_std: number
  roc_auc: number
  roc_auc_std: number
  brier_score: number
}

export interface PermutationRow {
  feature: string
  ap_importance_mean: number
  ap_importance_std: number
  roc_auc_importance_mean: number
}

export interface TreeShapRow {
  feature: string
  mean_abs_shap: number
  std_shap: number
}

export interface SubgroupAuditRow {
  split: string
  group_feature: string
  group: string
  n: number
  positive_n: number
  observed_positive_rate: number
  mean_predicted_probability: number
  sensitivity_recall: number
  specificity: number
  false_positive: number
  false_negative: number
  brier_score: number
}

export interface TwoWayAuditPair {
  pair: string
  rows: Array<{
    group: string
    n: number
    positive_n: number
    observed_positive_rate: number
    sensitivity_recall: number
    false_positive_rate: number
    false_negative: number
    false_positive: number
  }>
}

export interface ClusterProfile {
  cluster: number
  n: number
  share_percent: number
  yes_count: number
  yes_rate_percent: number
  wilson_95_percent: string
  mean_oof_probability_percent: number
  sensitivity_at_threshold: number
  specificity_at_threshold: number
  age_median: number
  semester_median: number
  cgpa_median: number
  cost_median: number
}

export interface ClusteringMethodRow {
  method: string
  family: string
  space: string
  n_clusters: number
  noise_percent: number
  min_cluster_size: number
  max_cluster_size: number
  silhouette_score: number
  calinski_harabasz: number
  davies_bouldin: number
  ari_vs_kmeans: number
  yes_rate_range_pp: number
}

export interface LearningCurvePoint {
  model: string
  train_samples: number
  train_score_mean: number
  val_score_mean: number
  val_score_std: number
  overfit_gap: number
}

export interface ThresholdComparisonRow {
  model: string
  threshold: number
  average_precision: number
  roc_auc: number
  log_loss: number
  brier_score: number
  balanced_accuracy: number
  precision: number
  recall_sensitivity: number
  specificity: number
  f1: number
  true_negative: number
  false_positive: number
  false_negative: number
  true_positive: number
}

export interface ModelObservatory {
  version: string
  generated_from: string
  source_sha256: string
  model_summary: {
    model_name: string
    selected_family: string
    selected_calibration: string
    frozen_threshold: number
    target_roc_auc: number
    target_roc_auc_reached: boolean
    validated_for_clinical_use: boolean
    inference_enabled: boolean
    screening_mode: string
    probability_range_holdout: string
    inference_gate_reason: string
  }
  holdout_metrics: ThresholdComparisonRow
  oof_threshold_comparison: ThresholdComparisonRow[]
  repeated_cv_comparison: RepeatedCvRow[]
  nested_cv_comparison: NestedCvRow[]
  explainability: {
    permutation_importance: PermutationRow[]
    treeshap_source_importance: TreeShapRow[]
  }
  subgroup_audits: SubgroupAuditRow[]
  two_way_oof_audits: TwoWayAuditPair[]
  clustering: {
    selected_k: number
    clusters: ClusterProfile[]
    method_comparison: ClusteringMethodRow[]
  }
  learning_curves: LearningCurvePoint[]
  overfit_root_cause: {
    encoded_feature_count: number
    rows_per_encoded_feature: number
    mixed_label_strata_count: number
    repeated_strata_count: number
    mixed_label_students: number
    repeated_strata_students: number
  }
  risk_bands: {
    lower_cutoff: number
    elevated_cutoff: number
    oof: RiskBandRow[]
    holdout: RiskBandRow[]
  }
}

export const edaAggregates = rawEda as unknown as EdaAggregates
export const modelObservatory = rawObservatory as unknown as ModelObservatory

export function parseWilsonBounds(wilson: string): [number, number] {
  const parts = wilson.split('-').map((s) => Number.parseFloat(s.trim()))
  if (parts.length === 2 && Number.isFinite(parts[0]) && Number.isFinite(parts[1])) {
    return [parts[0], parts[1]]
  }
  return [0, 0]
}

export function humanizeFeatureName(raw: string): string {
  const map: Record<string, string> = {
    Relationship_status: 'Relationship status',
    friend_circle: 'Active friend circle',
    Cost_without_study: 'Monthly living cost',
    Living_style: 'Living arrangement',
    Family_background: 'Family economic background',
    Marital_status: 'Marital status',
    Current_semester: 'Current semester',
    CGPA: 'Cumulative GPA',
    Age: 'Age',
    Gender: 'Gender',
    Health_condition: 'Health condition (excluded)',
    Home_division: 'Home division (excluded)',
  }
  return map[raw] ?? raw.replaceAll('_', ' ')
}

export function humanizeOrTerm(term: string): string {
  const map: Record<string, string> = {
    Cost_without_study: 'Monthly living cost (per SD)',
    CGPA: 'Cumulative GPA (per SD)',
    Age: 'Age (per SD)',
    Current_semester: 'Current semester (per SD)',
    'Relationship_status[T.Single]': 'Single vs. Complicated',
    'Relationship_status[T.In a Relationship]': 'In a Relationship vs. Complicated',
    'friend_circle[T.Yes]': 'Has friend circle vs. No',
    'Gender[T.Male]': 'Male vs. Female',
    'Living_style[T.Family]': 'Living with Family vs. Bachelor',
    'Family_background[T.Middle class]': 'Middle vs. Lower-middle class',
    'Family_background[T.Rich class]': 'Rich vs. Lower-middle class',
    'Marital_status[T.Unmarried]': 'Unmarried vs. Married',
    'Marital_status[T.Separated]': 'Separated vs. Married',
  }
  return map[term] ?? term.replaceAll('_', ' ')
}
