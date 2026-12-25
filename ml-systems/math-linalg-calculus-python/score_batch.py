"""Task 8: score a telemetry batch with all saved models and write an incident report."""
import argparse
import json
import numpy as np
import pandas as pd
from scipy.linalg import solve_triangular
from common import DATA, MODELS, REPORTS, FEATURES, CATEGORIES, Standardizer, add_bias, sigmoid
from metrics import precision_recall_f1
import mlp


def scaler_from(npz):
    sc = Standardizer()
    sc.mean_, sc.std_ = npz["mean"], npz["std"]
    return sc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="new_batch.csv")
    ap.add_argument("--output", default="incident_report.json")
    args = ap.parse_args()

    df = pd.read_csv(DATA / args.input)
    missing = [c for c in FEATURES if c not in df.columns]
    if missing:
        raise SystemExit(f"input is missing columns: {missing}")
    if df[FEATURES].isna().any().any():
        raise SystemExit("input contains NaN values; fix the exporter before scoring")

    X = df[FEATURES].to_numpy(float)
    lr_m, g_m, m_m = (np.load(MODELS / f) for f in ("logreg.npz", "gauss.npz", "mlp.npz"))
    thr = json.loads((REPORTS / "metrics.json").read_text())

    p_inc = sigmoid(add_bias(scaler_from(lr_m).transform(X)) @ lr_m["w"])
    Zg = scaler_from(g_m).transform(X)
    d2 = np.sum(solve_triangular(g_m["L"], (Zg - g_m["mu"]).T, lower=True) ** 2, axis=0)
    params = {k: m_m[k] for k in ("W1", "b1", "W2", "b2")}
    cat_pred = mlp.forward(params, scaler_from(m_m).transform(X))[0].argmax(axis=1)

    alert_clf = p_inc >= thr["threshold_f1"]
    alert_anom = d2 > float(g_m["threshold"])
    alert = alert_clf | alert_anom
    root = np.where(cat_pred > 0, np.array(CATEGORIES)[cat_pred], "unknown_anomaly")

    report = {
        "input": args.input,
        "rows": int(len(df)),
        "alerts": int(alert.sum()),
        "alerts_by_source": {
            "classifier": int(alert_clf.sum()),
            "anomaly_detector": int(alert_anom.sum()),
            "both": int((alert_clf & alert_anom).sum()),
        },
        "root_cause_counts": {
            name: int(np.sum(alert & (root == name)))
            for name in CATEGORIES[1:] + ["unknown_anomaly"]
        },
        "top_anomalies": [
            {
                "row": int(i),
                "mahalanobis_sq": round(float(d2[i]), 3),
                "p_incident": round(float(p_inc[i]), 4),
                "root_cause": str(root[i]) if alert[i] else "none",
            }
            for i in np.argsort(-d2)[:5]
        ],
    }

    if "incident" in df.columns:
        y = df["incident"].to_numpy(int)
        P, R, F = precision_recall_f1(y, alert.astype(int))
        detected = alert & (y == 1)
        rc_acc = float(np.mean(cat_pred[detected] == df["category"].to_numpy(int)[detected])) if detected.any() else 0.0
        report["evaluation"] = {
            "precision": round(P, 4),
            "recall": round(R, 4),
            "f1": round(F, 4),
            "root_cause_accuracy_on_detected": round(rc_acc, 4),
        }

    REPORTS.mkdir(exist_ok=True)
    (REPORTS / args.output).write_text(json.dumps(report, indent=2, sort_keys=True))
    print(f"rows={report['rows']} alerts={report['alerts']} by_source={report['alerts_by_source']}")
    print(f"root causes: {report['root_cause_counts']}")
    if "evaluation" in report:
        print(f"evaluation: {report['evaluation']}")
    print(f"report written to reports/{args.output}")


if __name__ == "__main__":
    main()
