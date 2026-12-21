#!/usr/bin/env python3
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd
from drain3 import TemplateMiner
from drain3.template_miner_config import TemplateMinerConfig
from drain3.masking import MaskingInstruction

sys.path.insert(0, str(Path(__file__).resolve().parent))
from log_core import rare_templates, fuse
from aiops_eval import report

ROOT = Path(__file__).resolve().parent.parent
TRAIN_ROWS = 7200

config = TemplateMinerConfig()
config.drain_sim_th = 0.4
config.drain_depth = 4
config.masking_instructions = [
    MaskingInstruction(r"((?<=[^A-Za-z0-9])|^)(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})((?=[^A-Za-z0-9])|$)", "IP"),
    MaskingInstruction(r"((?<=[^A-Za-z0-9])|^)([\-\+]?\d+)((?=[^A-Za-z0-9])|$)", "NUM"),
]
miner = TemplateMiner(config=config)

records = []
with open(ROOT / "data/app.log") as fh:
    for line in fh:
        ts, host, content = line.rstrip("\n").split(" ", 2)
        records.append((ts, miner.add_log_message(content)["cluster_id"]))

events = pd.DataFrame(records, columns=["ts", "cluster_id"])
events["minute"] = (
    pd.to_datetime(events["ts"], format="%Y-%m-%dT%H:%M:%SZ", utc=True)
    .dt.tz_localize(None)
    .dt.floor("min")
)
metrics = pd.read_csv(ROOT / "data/metrics.csv", parse_dates=["timestamp"])
counts = pd.crosstab(events["minute"], events["cluster_id"]).reindex(
    pd.DatetimeIndex(metrics["timestamp"]), fill_value=0
)
presence = (counts.iloc[:TRAIN_ROWS] > 0).mean(axis=0)
clusters = sorted(miner.drain.clusters, key=lambda c: c.size, reverse=True)
tpl = pd.DataFrame([
    {
        "cluster_id": c.cluster_id,
        "size": c.size,
        "presence_train": round(float(presence.get(c.cluster_id, 0.0)), 4),
        "template": c.get_template(),
    }
    for c in clusters
])
print(f"lines={len(events)} clusters={len(tpl)}\n")
print(tpl.to_string(index=False))
tpl.to_csv(ROOT / "reports/log_templates.csv", index=False)

rare = rare_templates(counts.iloc[:TRAIN_ROWS], 0.02)
print(f"\nrare cluster ids (presence < 2% of training minutes): {rare}")
log_score = counts[rare].sum(axis=1).to_numpy() if rare else np.zeros(len(counts))
log_flag = log_score[TRAIN_ROWS:] > 0

scores = pd.read_csv(ROOT / "reports/iforest_test_scores.csv")
y_test, metric_flag = scores["label"].to_numpy(), scores["flag"].to_numpy()
print()
res = {
    "metric_only": report("metric only (iforest)", y_test, metric_flag),
    "log_only": report("log only (rare templates)", y_test, log_flag),
    "or": report("fusion OR", y_test, fuse(metric_flag, log_flag, "or")),
    "and": report("fusion AND", y_test, fuse(metric_flag, log_flag, "and")),
}
pd.DataFrame({"timestamp": scores["timestamp"], "log_score": log_score[TRAIN_ROWS:]}).to_csv(
    ROOT / "reports/log_scores_test.csv", index=False
)
with open(ROOT / "reports/log_metrics.json", "w") as fh:
    json.dump({"n_lines": len(events), "n_clusters": len(tpl), "rare_clusters": rare, **res}, fh, indent=2)
