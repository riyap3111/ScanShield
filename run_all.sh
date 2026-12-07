#!/usr/bin/env bash
# Reproduce every ScanShield output from the raw data. Usage: bash run_all.sh
#
#   01-06  Deliverable 2: audit, cleaning, EDA, feature sets and splits, baselines, summary
#   07-14  Deliverable 3: feature engineering, model tuning, evaluation and error analysis,
#          generalization, adversarial evasion and defense, responsible AI, monitoring
#   15-22  Deliverable 4: slow-scan simulation, final model selection, the invariant
#          model and ensemble, the model card and the audit of commitments, the
#          confidence intervals and cost measurements, the whole-day ensemble
#          monitoring baselines, the ensemble at the recommended operating point,
#          and the report diagrams
#
# Steps 10, 13 and 20 also read the other CICIDS2017 day files. The directory defaults to
# ~/Desktop/CICIDS_dataset and is overridden with SCANSHIELD_EXTERNAL_DIR (see
# data/README.md). They skip themselves with a message if those files are absent.
#
# XGBoost needs an OpenMP runtime: `brew install libomp`, or `python src/install_libomp.py`
# where Homebrew is unavailable. Without it, step 08 skips XGBoost and the rest still runs.
set -euo pipefail
cd "$(dirname "$0")/src"
start=$(date +%s)

D2="01_load_and_audit 02_clean 03_eda 04_features_and_split 05_baselines"
D3="07_feature_engineering 08_train_models 09_evaluate 10_generalization 11_adversarial 12_responsible_ai 13_monitoring"
D4="15_slow_scan_simulation 16_final_model_selection 18_invariant_model 17_model_card_and_goals"
D4B="19_report_additions 20_ensemble_monitoring 22_tightened_ensemble 21_report_diagrams"

for s in $D2; do
  echo "=== $s ==="
  python "$s.py"
done
echo "=== 06_write_summary ==="
python 06_write_summary.py

for s in $D3; do
  echo "=== $s ==="
  python "$s.py"
done
echo "=== 14_write_summary_d3 ==="
python 14_write_summary_d3.py

for s in $D4; do
  echo "=== $s ==="
  python "$s.py"
done

for s in $D4B; do
  echo "=== $s ==="
  python "$s.py"
done

end=$(date +%s)
echo "{\"total_seconds\": $((end-start))}" > ../outputs/metrics/runtime.json
echo
echo "Done in $((end-start)) seconds."
echo "Build the reports with:"
echo "  python ../reports/build_deliverable3.py"
echo "  python ../reports/build_deliverable4.py"
echo "Run the analyst dashboard with:"
echo "  streamlit run ../dashboard/app.py"
