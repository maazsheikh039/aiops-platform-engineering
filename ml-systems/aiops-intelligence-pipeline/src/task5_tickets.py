#!/usr/bin/env python3
import json, sys
from pathlib import Path
import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline

sys.path.insert(0, str(Path(__file__).resolve().parent))
from text_core import top_terms

ROOT = Path(__file__).resolve().parent.parent
df = pd.read_csv(ROOT / "data/tickets.csv")
X_tr, X_te, y_tr, y_te = train_test_split(
    df["text"], df["category"], test_size=0.2, random_state=42, stratify=df["category"]
)
pipe = Pipeline([
    ("tfidf", TfidfVectorizer(sublinear_tf=True, min_df=2)),
    ("clf", LogisticRegression(max_iter=2000)),
])
grid = {"tfidf__ngram_range": [(1, 1), (1, 2)], "clf__C": [0.1, 1.0, 10.0]}
gs = GridSearchCV(
    pipe, grid, cv=StratifiedKFold(5, shuffle=True, random_state=42), scoring="f1_macro", n_jobs=2
)
gs.fit(X_tr, y_tr)
print(f"best params: {gs.best_params_} CV f1_macro={gs.best_score_:.3f}")

best = gs.best_estimator_
pred = best.predict(X_te)
labels = sorted(df["category"].unique())
print("\n" + classification_report(y_te, pred, digits=3))
print("confusion matrix (rows=true, cols=pred):")
print(pd.DataFrame(confusion_matrix(y_te, pred, labels=labels), index=labels, columns=labels))
print("\nTop terms per class:")
for cls, terms in top_terms(best, 5).items():
    print(f"  {cls:<15} {', '.join(terms)}")

new = [
    "Monitoring shows tls handshake failures and packet loss on search",
    "Node not ready and disk full on inventory cluster",
    "Suspicious login followed by privilege escalation on auth",
    "API returns 500 error after the latest deployment",
]
print("\nNew tickets:")
for text, cat, p in zip(new, best.predict(new), best.predict_proba(new).max(axis=1)):
    print(f"  [{cat:<14} {p:.2f}] {text}")

joblib.dump(best, ROOT / "models/ticket_clf.joblib")
bp = {k: (list(v) if isinstance(v, tuple) else v) for k, v in gs.best_params_.items()}
with open(ROOT / "reports/ticket_metrics.json", "w") as fh:
    json.dump(
        {
            "best_params": bp,
            "cv_f1_macro": round(gs.best_score_, 4),
            "accuracy": round(accuracy_score(y_te, pred), 4),
            "f1_macro": round(f1_score(y_te, pred, average="macro"), 4),
        },
        fh,
        indent=2,
    )
