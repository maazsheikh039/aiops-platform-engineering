import json, joblib, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt, mlflow, numpy as np, pandas as pd, shap
from common import ART, EXPERIMENT, load_series, split_masks
from features import make_features

model = joblib.load(ART / "lgbm_tuned.joblib")
X, y = make_features(load_series()[0])
Xte = X[split_masks(X.index)["test"]]
explainer = shap.TreeExplainer(model)
sv = explainer.shap_values(Xte)
err = float(np.abs(explainer.expected_value + sv.sum(axis=1) - model.predict(Xte, raw_score=True)).max())
imp = pd.Series(np.abs(sv).mean(axis=0), index=Xte.columns).sort_values(ascending=False)
imp.to_csv(ART / "shap_importance.csv", header=["mean_abs_shap"])
shap.summary_plot(sv, Xte, show=False, max_display=12)
plt.tight_layout(); plt.savefig(ART / "shap_summary.png", dpi=90); plt.close()
top = imp.index[0]
shap.dependence_plot(top, sv, Xte, show=False)
plt.tight_layout(); plt.savefig(ART / "shap_dependence_top.png", dpi=90); plt.close()
i = int(np.argmax(model.predict_proba(Xte)[:, 1]))
mlflow.set_experiment(EXPERIMENT)
with mlflow.start_run(run_name="shap-explanations"):
    for f in ("shap_importance.csv", "shap_summary.png", "shap_dependence_top.png"):
        try:
            mlflow.log_artifact(str(ART / f))
        except PermissionError:
            pass
    with open(ART / "shap_summary.json", "w", encoding="utf-8") as fh:
        json.dump({"top_feature": top, "additivity_error": err, "top_alarm_time": str(Xte.index[i])}, fh, indent=2)
