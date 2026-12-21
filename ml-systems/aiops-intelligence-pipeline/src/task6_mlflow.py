#!/usr/bin/env python3
import json, os
from pathlib import Path
import mlflow
import mlflow.sklearn
import pandas as pd
from mlflow import MlflowClient
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parent.parent
MODEL_NAME, EXPERIMENT = "incident-classifier", "incident-classifier"

mlflow.set_tracking_uri(os.environ.get("MLFLOW_TRACKING_URI", "http://127.0.0.1:5000"))
mlflow.set_experiment(EXPERIMENT)
client = MlflowClient()

df = pd.read_csv(ROOT / "data/tickets.csv")
X_tr, X_te, y_tr, y_te = train_test_split(
    df["text"], df["category"], test_size=0.2, random_state=42, stratify=df["category"]
)

for C in [0.1, 1.0, 10.0]:
    with mlflow.start_run(run_name=f"logreg-C{C}"):
        pipe = Pipeline([
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=2)),
            ("clf", LogisticRegression(C=C, max_iter=2000)),
        ])
        pipe.fit(X_tr, y_tr)
        pred = pipe.predict(X_te)
        f1 = f1_score(y_te, pred, average="macro")
        mlflow.log_params({"model": "LogisticRegression", "C": C, "ngram_range": "1-2", "min_df": 2})
        mlflow.log_metrics({"accuracy": accuracy_score(y_te, pred), "f1_macro": f1})
        mlflow.set_tags({"dataset": "tickets.csv", "team": "aiops"})
        mlflow.log_text(classification_report(y_te, pred), "classification_report.txt")
        mlflow.sklearn.log_model(pipe, artifact_path="model", registered_model_name=MODEL_NAME)
        print(f"run logreg-C{C} f1_macro={f1:.4f}")

exp = client.get_experiment_by_name(EXPERIMENT)
best = client.search_runs([exp.experiment_id], order_by=["metrics.f1_macro DESC"], max_results=1)[0]
version = next(v for v in client.search_model_versions(f"name='{MODEL_NAME}'") if v.run_id == best.info.run_id)
client.set_registered_model_alias(MODEL_NAME, "champion", version.version)
print(f"champion -> version {version.version} (run {best.info.run_name}, f1_macro={best.data.metrics['f1_macro']:.4f})")

champion = mlflow.sklearn.load_model(f"models:/{MODEL_NAME}@champion")
print("champion predicts:", champion.predict(["deadlock and replication lag on payments"])[0])
with open(ROOT / "reports/mlflow_champion.json", "w") as fh:
    json.dump(
        {"model": MODEL_NAME, "version": version.version, "run_id": best.info.run_id, "f1_macro": best.data.metrics["f1_macro"]},
        fh,
        indent=2,
    )
