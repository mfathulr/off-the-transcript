from pathlib import Path

import nbformat as nbf


ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / "notebooks/v2"
SETUP = "from src.phase05.notebook import load_observatory\nimport pandas as pd\nimport matplotlib.pyplot as plt\nfrom IPython.display import display\nresearch = load_observatory()"


def write(name, cells):
    notebook = nbf.v4.new_notebook()
    notebook.cells = [nbf.v4.new_markdown_cell(text) if kind == "md" else nbf.v4.new_code_cell(text.replace("\nplt.show()", "\nfig.tight_layout()\nplt.show()"))
                      for kind, text in cells]
    notebook.metadata = {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                         "language_info": {"name": "python"},
                         "research_export": "data/research/v2_observatory.json"}
    nbf.write(notebook, DESTINATION / f"{name}.ipynb")


def main():
    DESTINATION.mkdir(parents=True, exist_ok=True)
    write("00_data_preparation", [
        ("md", """# Off the Transcript: an exploratory study of student mental health
## 00 · Data, eligibility, and unanswered questions

The outcome is a recorded `Depression` survey label. Its construction has not been verified against a clinical assessment. This project studies associations and internal prediction of that label; it does not estimate future incidence or individual clinical risk.

The local source contains 4,464 rows. A historical deterministic split placed 3,571 in development and 893 in a holdout. V2 model development used the 3,571 rows only. The historical holdout has a v1 result, but it was not opened or scored during v2 development. The six original notebooks and their files remain recoverable through the frozen local baseline; this v2 sequence is a separate interpretation."""),
        ("code", SETUP),
        ("code", "display(pd.Series(research['research_scope'], name='value').to_frame())\ndisplay(pd.Series(research['data_quality'], name='value').to_frame())"),
        ("md", """### What the source supports

The local quality check found no missing fields or exact duplicate rows. It retained 37 development rows with unusual boundary values pending source clarification. Repeated *coarse predictor profiles* can have different labels: 311 of 684 repeated profiles are mixed. That observation does not prove irreducible noise, a performance ceiling, or respondent-level inconsistency. Identity and omitted information remain unknown.

Ten context predictors are eligible. `Health_condition` was excluded because its timing and relationship to the recorded outcome could cause severe target leakage. `Home_division` was excluded because survey-specific geography could undermine portability. Neither is reintroduced in v2."""),
        ("code", "display(pd.DataFrame({'predictor': research['research_scope']['predictors']}))\ndisplay(pd.DataFrame([{'excluded': x} for x in research['research_scope']['excluded_predictors']]))"),
        ("md", """### Provenance limits

The split manifest and baseline reference are hash-linked in the research export. Source documentation is still needed for the questionnaire, outcome definition, recruitment, sampling frame, collection dates, predictor timing, respondent identity, and whether this sample represents any larger student population. Until these questions are answered, neither the historical split nor repeated cross-validation establishes external validity.

**Next:** Notebook 01 examines development-set patterns as associations and uses them to state research hypotheses."""),
    ])
    write("01_eda", [
        ("md", """# 01 · What varies in the development survey?

All target-aware descriptive statistics in this notebook refer to the 3,571 development observations. They describe the recorded survey label, not diagnosed depression. The historical EDA aggregates are reused; no holdout data is read."""),
        ("code", SETUP),
        ("md", """### Social context and academic measurements

The recorded positive-label rate was 26.9% overall. In the historical development EDA, `Single` respondents had a 36.0% positive-label rate versus 11.4% for `In a Relationship`. The median CGPA difference between label groups was −0.08, with rank-biserial effect −0.116. These comparisons describe the sample and can reflect confounding, measurement, or recruitment patterns."""),
        ("code", "display(pd.DataFrame(research['statistical_eda']['relationship_gender_counts']))\ndisplay(pd.DataFrame(research['statistical_eda']['cgpa_friend_counts']))"),
        ("md", """### Adjusted associations and exploratory interactions

The archived EDA tested several interactions with multiplicity adjustment. The Gender × relationship-status pattern includes **0 positive labels among 214 male respondents recorded as in a relationship**. This creates quasi-complete separation for a logistic interaction and makes coefficient estimates unstable. It cannot be interpreted as zero individual risk. The CGPA × friend-circle pattern is also exploratory: the measured association does not show that changing a social factor would change an outcome."""),
        ("code", "display(pd.DataFrame(research['statistical_eda']['interaction_tests']))"),
        ("md", """### Hypotheses passed to modeling

1. Social-status predictors may carry substantial predictive information, with redundancy among correlated fields.
2. Smooth Age and Cost representations may help a regularized additive model.
3. A small number of interactions may help a linear model more than a tree model.
4. A high aggregate score can conceal weak performance in a subgroup.

These hypotheses motivated bounded Phase 02–04 experiments on the same development data. They do not become independent confirmation merely because the later models used nested CV. **Next:** Notebook 02 compares approved model families and their generalization gaps."""),
    ])
    write("02_baseline_benchmarking", [
        ("md", """# 02 · Baselines, regularization, and generalization

The prevalence-only classifier anchors Average Precision near the development prevalence. The approved families were compared under repeated nested CV in Phase 04. Each candidate row below used its own training-selected hyperparameters and calibration method. The complete selection procedure is reported separately in Notebook 03."""),
        ("code", SETUP),
        ("code", "candidates = research['repeated_nested_cv']['candidates']\ndisplay(pd.DataFrame([{'family': c['family'], **c['mean_across_repeats'], 'AP gap': c['train_validation_ap_gap_mean'], 'selection + fit seconds': c['mean_selection_and_fit_seconds']} for c in candidates]).round(4))"),
        ("code", "import matplotlib.pyplot as plt\nview = sorted(candidates, key=lambda c: c['mean_across_repeats']['average_precision'])\nfig, ax = plt.subplots(figsize=(7, 3.5))\nax.barh([c['family'] for c in view], [c['mean_across_repeats']['average_precision'] for c in view], color='#214E44')\nax.set(xlabel='AP · mean of three within-repeat pooled scores', title='Phase 04 candidate AP · n=3,571')\nplt.show()"),
        ("md", """### Capacity has a cost

The selected Random Forest used 150 trees with depth at most 8 and at least 5 observations per leaf. Its mean train–validation AP gap was 0.157 across outer folds. XGBoost had a smaller gap of 0.062; additive EBM had 0.014, though both had lower AP. The historical v1 regularization sweep below is context, **not** another v2 repeated-CV comparison. Looser forests could fit training labels much more closely without a stable validation gain."""),
        ("code", "display(pd.DataFrame(research['regularization_context']['rf_sweep']).round(4))"),
        ("md", """### One representative learning curve

The curve uses one outer-training partition and one inner validation partition. More fitted observations raised this partition's validation AP from about 0.477 to 0.513, while training AP remained higher. It is a diagnostic of this split and configuration. It cannot establish an absolute performance ceiling or prove that further data would not help."""),
        ("code", "display(pd.DataFrame(research['learning_curve']['rows']).round(4))"),
        ("md", """Model complexity, predictive discrimination, probability quality, and runtime are separate considerations. The table does not imply clinical utility. **Next:** Notebook 03 explains which procedure was selected and what its repeated evaluation actually estimates."""),
    ])
    write("03_model_tuning_and_evaluation", [
        ("md", """# 03 · Nested evaluation and the locked research model

Phase 02 registered bounded model spaces; Phase 03 compared feature representations; Phase 04 repeated the nested procedure three times with five outer and three inner folds. All preprocessing, tuning, and calibration choices stayed inside outer-training. The same respondents appear in each repeat, so repeat results are never pooled as independent observations."""),
        ("code", SETUP),
        ("code", "r = research['repeated_nested_cv']\ndisplay(pd.DataFrame(r['complete_procedure']['within_repeat_pooled']).round(4))\ndisplay(pd.Series(r['complete_procedure']['mean_across_repeats'], name='mean').to_frame().round(4))"),
        ("md", """### Feature experiments and calibration

Holding estimator settings fixed, dropping the social group reduced mean outer-fold AP from 0.501 to 0.395 for Random Forest, and from 0.500 to 0.383 for XGBoost. This is predictive dependence, not causal importance. The registered combined interaction representation improved spline logistic in Phase 03, but was still behind Random Forest in Phase 04. Candidate selection, complete-procedure evaluation, and the final full-development fit answer different questions."""),
        ("code", "ab = pd.DataFrame(research['feature_ablation']['rows'])\ndisplay(ab[ab['representation'].isin(['all','drop_social','drop_academic'])].round(4))\ndisplay(pd.DataFrame(research['calibration']['mean_within_repeat_pooled']['rf_regularized']).T.round(4))"),
        ("code", "rf_cal = research['calibration']['mean_within_repeat_pooled']['rf_regularized']\nfig, ax = plt.subplots(figsize=(6, 3))\nax.scatter(list(rf_cal), [rf_cal[m]['brier_score'] for m in rf_cal], color='#214E44', s=60)\nax.set(ylabel='Brier score · lower is better', title='Random Forest calibration · n=3,571')\nplt.show()"),
        ("md", """The complete model-and-calibration procedure achieved mean within-repeat pooled AP **0.503**, ROC-AUC **0.744**, Brier **0.1679**, Brier skill **0.146**, and log loss **0.5012**. It selected Random Forest in 13 of 15 outer folds, and the combined-interaction spline model in two. Candidate-specific Random Forest AP averaged 0.509; that number is not the complete procedure's estimate. Sigmoid calibration slightly improved Random Forest Brier and log loss while AP stayed within the registered practical tolerance. Isotonic did not provide a defensible overall benefit.

The registered full-development selection rule chose a Random Forest with sigmoid calibration. The saved artifact was fitted on all 3,571 development observations. It has **no independent v2 evaluation** and did not replace the historical v1 or live model."""),
        ("code", "display(pd.Series(research['final_research_model'], name='value').to_frame())"),
        ("md", """### The archived v1 holdout is a different result

An older, uncalibrated Random Forest was evaluated in the historical v1 notebook on 893 holdout rows: AP **0.4795**, ROC-AUC **0.7346**, Brier **0.1715**, and log loss **0.5119**. That evaluation belongs to a different artifact and research path. It is neither a holdout test of the final v2 pipeline nor independent evidence for the v2 selection procedure."""),
        ("code", "display(pd.Series(research['historical_v1_holdout'], name='historical v1 only').to_frame())"),
        ("md", """### Protocol for a future independent evaluation

1. **Define the target population before collection.** Document institution, geography, dates, eligibility, recruitment channels, response rate, and whether repeat respondents can be identified without exposing identity.
2. **Audit the source and outcome.** Obtain the original questionnaire, codebook, survey-label construction, response options, missing-data rules, and timing. Use the same outcome definition as development or state why compatibility failed.
3. **Check predictor availability and timing.** Measure the ten eligible predictors before or at the intended prediction time using compatible units and categories. Keep `Health_condition` and `Home_division` outside this locked procedure. Document missingness and any unavailable field before scoring.
4. **Lock the assessment.** Apply the hashed fitted v2 pipeline once, without refitting, recalibration, feature selection, threshold optimization, or changing score bands on the evaluation data. Record incompatibilities and abstentions.
5. **Report discrimination and probabilities.** Calculate AP alongside prevalence, ROC-AUC, Brier and skill, log loss, calibration intercept/slope, and reliability curves. Report uncertainty with participant-level resampling appropriate to the sampling design.
6. **Audit transport and subgroups.** Compare feature and score distributions with development data; assess Gender, relationship status, their intersection, and other sufficiently sized groups. Report event counts, undefined metrics, calibration, and descriptive errors. Avoid claims for sparse cells.
7. **Decide transportability before any update.** Require compatible measurements, adequate sample and event counts, acceptable probability quality, and no unacceptable subgroup failure under a predeclared intended use. Otherwise report nontransportability. Any model update starts a new study and needs new evaluation data.

No documented independent compatible dataset is currently available. The historical 893-row holdout was used in v1 research and does not meet this independent-evaluation requirement. **Next:** Notebook 04 examines model behavior and failure modes."""),
    ])
    write("04_explainability_and_error_analysis", [
        ("md", """# 04 · Held-out importance and model failures

The Phase 05A explanation reconstructs each of the 15 Phase 04 Random Forest outer-fold fits, verifies its native predictions against saved out-of-fold values, and permutes source features on the matching held-out partition. Importance is the fall in held-out AP or rise in Brier after shuffling. It describes the **Random Forest candidate**, not the complete procedure, which selected a different family in two folds. Correlated predictors can share or obscure importance."""),
        ("code", SETUP),
        ("code", "importance = pd.DataFrame(research['explainability']['rf_permutation']['rows'])\ndisplay(importance[['feature','ap_drop_mean','ap_drop_fold_sd','brier_increase_mean','top_three_repeats']].round(4))"),
        ("code", "single = importance[~importance.feature.str.startswith('group_')].sort_values('ap_drop_mean').tail(10)\nfig, ax = plt.subplots(figsize=(7, 4))\nax.barh(single.feature, single.ap_drop_mean, color='#214E44')\nax.set(xlabel='Mean held-out AP drop', title='RF held-out permutation · n=3,571')\nplt.show()"),
        ("md", """`Relationship_status` had the largest single-feature mean AP drop, about **0.141**; jointly permuting the social group reduced AP by about **0.200**. Its rank was in the top three in every repeat. Permutation measures dependence of a fitted predictor on the available fields. It does not establish that changing relationship status would change a person's survey response or health.

The additive EBM reference has ten main-effect terms. Its held-out log-odds term magnitudes describe one reconstructed EBM fit, not the selected Random Forest or calibrated probabilities. Historical TreeSHAP results in the v1 notebook explain an older base model on a different sample; they are not reused as an additive explanation of the final sigmoid-calibrated probability."""),
        ("code", "display(pd.DataFrame(research['explainability']['ebm_reference']['terms']).head(10).round(4))"),
        ("code", "functions = research['explainability']['ebm_reference']['representative_functions']\ndisplay(pd.DataFrame([{'term': f['term'], **point} for f in functions[:2] for point in f['representative_points']]).round(4))"),
        ("md", """### Subgroup errors

In the development data, 134 of 1,173 respondents recorded as in a relationship had positive survey labels. The Phase 04 Random Forest candidate identified **0 of 134** at the fixed descriptive 0.5 threshold in each repeat. That threshold was not optimized or proposed for clinical use. The 214 male respondents in that relationship category had no positive recorded labels; within-group AP, ROC-AUC, and sensitivity are undefined. The count cannot establish zero individual risk. Remaining predictors can act as proxies, and calibration alone does not resolve fairness concerns."""),
        ("code", "display(pd.DataFrame(research['subgroup_limitations']['rows'])[['group_feature','group','n','positive_n','mean_predicted_probability','average_precision','brier_score','sensitivity','false_negative','false_positive']].round(4))"),
        ("md", """### Historical descriptive score ranges

The cut points below 0.20, 0.20 to below 0.35, and at or above 0.35 are historical descriptive ranges. They are not validated clinical levels. Positive survey labels occur in the lowest band: 135, 138, and 155 across the three repeats. These are repeated predictions for the same people, so the counts must not be added together. A low model probability does not imply individual safety."""),
        ("code", "display(pd.DataFrame([{'repeat': r['repeat'], **{row['band']: f\"{row['positive_n']}/{row['n']} ({row['observed_rate']:.1%})\" for row in r['rows']}} for r in research['descriptive_bands']['repeats']]))"),
        ("md", """The central result is a distinction: ranking, probability calibration, subgroup reliability, and applicability are different properties. **Next:** Notebook 05 keeps unsupervised student-context clustering separate from supervised prediction."""),
    ])
    write("05_student_clustering", [
        ("md", """# 05 · Contextual clustering, separate from prediction

The historical development-only clustering grouped respondents using context predictors without fitting to the survey label. Label rates were overlaid afterward. This is an exploratory description of the sample, not another predictor, not a validated student taxonomy, and not evidence that clustering improves the supervised model."""),
        ("code", SETUP),
        ("code", "cluster = research['clustering_context']\ndisplay(pd.DataFrame(cluster['k_diagnostics']).round(4))\ndisplay(pd.DataFrame(cluster['clusters']).round(2))"),
        ("md", """For KMeans with `k=3`, the historical subsample adjusted Rand index was **0.9403**, indicating that this fitted partition was fairly stable under its subsampling procedure. The silhouette was only **0.1573**; `k=2` scored **0.1615**. These low separation values do not support a claim of naturally distinct student populations. The clusters contained 922, 1,218, and 1,431 respondents, with post-hoc positive-label rates of 32.2%, 21.8%, and 27.9%. Those rates are observational overlays and may reflect the same confounding and measurement issues seen in EDA.

The historical clustering comparison included several algorithms; v2 does not repeat the search. Its source is marked as **v1 unsupervised context** in the export so these diagnostics cannot be confused with v2 nested-CV model performance."""),
        ("md", """## What the study supports

Within the available survey development data, social-context fields carried useful predictive information and the locked selection procedure usually chose a regularized Random Forest. Sigmoid calibration modestly improved its probability quality. The strongest aggregate candidate still missed every positive in one relationship-status subgroup at the fixed descriptive 0.5 threshold. The recorded label, sampling process, timing, respondent identity, and population transport remain unresolved.

This is an individual research portfolio study of a survey label, not a diagnostic tool, screening instrument, treatment guide, or operational decision system. Future work requires documented independent, compatible data and a locked evaluation protocol before any applicability claim."""),
    ])
    print("Created six v2 research notebooks")


if __name__ == "__main__":
    main()
