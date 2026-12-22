"""Print the local model directory whose run_id matches the 'champion' alias."""
import glob, json, os, sys
from mlflow import MlflowClient
mv = MlflowClient().get_model_version_by_alias("aiops-window-ae", "champion")
print(f"champion = version {mv.version}, run {mv.run_id}", file=sys.stderr)
for cfg in glob.glob("models/*/model_config.json"):
    if json.load(open(cfg))["run_id"] == mv.run_id:
        print(os.path.dirname(cfg))
        sys.exit(0)
sys.exit(f"no local model directory matches champion run {mv.run_id}")
