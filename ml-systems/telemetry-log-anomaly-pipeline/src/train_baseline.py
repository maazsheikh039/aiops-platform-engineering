import json, time, lightgbm as lgb, mlflow
from sklearn.metrics import average_precision_score, f1_score, roc_auc_score
from xgboost import XGBClassifier
from common import ART, EXPERIMENT, load_series, split_masks
from features import make_features

X, y = make_features(load_series()[0])
m = split_masks(X.index)
Xtr, ytr, Xte, yte = X[m["train"]], y[m["train"]], X[m["test"]], y[m["test"]]
spw = float((ytr == 0).sum() / max(1, int((ytr == 1).sum())))

models = {
    "xgboost": XGBClassifier(n_estimators=300, max_depth=5, learning_rate=0.05, tree_method="hist", subsample=0.8, colsample_bytree=0.8, n_jobs=2, scale_pos_weight=spw, eval_metric="aucpr", random_state=42),
    "lightgbm": lgb.LGBMClassifier(n_estimators=300, num_leaves=31, learning_rate=0.05, subsample=0.8, subsample_freq=1, colsample_bytree=0.8, scale_pos_weight=spw, n_jobs=2, verbose=-1, random_state=42),
}

mlflow.set_experiment(EXPERIMENT)
results = {}
for name, model in models.items():
    with mlflow.start_run(run_name=f"baseline-{name}"):
        t0 = time.time()
        model.fit(Xtr, ytr)
        fit_s = time.time() - t0
        p = model.predict_proba(Xte)[:, 1]
        res = {"roc_auc": float(roc_auc_score(yte, p)), "pr_auc": float(average_precision_score(yte, p)), "f1_at_0.5": float(f1_score(yte, (p >= 0.5).astype(int), zero_division=0)), "fit_seconds": float(fit_s)}
        mlflow.log_params({"model": name, "scale_pos_weight": spw})
        mlflow.log_metrics({k.replace("@", "_"): v for k, v in res.items()})
        results[name] = res
results["test_positive_rate"] = float(yte.mean())
with open(ART / "metrics_baseline.json", "w") as f:
    json.dump(results, f, indent=2)
print("TASK2_OK")
