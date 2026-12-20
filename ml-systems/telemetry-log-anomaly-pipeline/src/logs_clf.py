import json, lightgbm as lgb, numpy as np, pandas as pd
from scipy import sparse
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.metrics import average_precision_score, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from common import ART, BASE

df = pd.read_csv(BASE / "data/loghub/BGL_2k.log_structured.csv")
y = (df["Label"] != "-").astype(int).to_numpy()

def build_features(df_in, use_metadata):
    vec = CountVectorizer(token_pattern=r"[A-Za-z]{3,}", lowercase=True, min_df=2, binary=True)
    X_text = vec.fit_transform(df_in["Content"].astype(str))
    names = [f"tok_{t}" for t in vec.get_feature_names_out()]
    if use_metadata:
        meta = pd.get_dummies(df_in[["Level", "Component"]].astype(str))
        X_out = sparse.hstack([X_text, sparse.csr_matrix(meta.to_numpy(dtype=np.float32))])
        names += meta.columns.tolist()
    else:
        X_out = X_text
    return X_out.astype(np.float32).tocsr(), names

results = {}
for variant, use_meta in (("content+metadata", True), ("content_only", False)):
    X, names = build_features(df, use_meta)
    clf = lgb.LGBMClassifier(n_estimators=200, num_leaves=15, learning_rate=0.05, min_child_samples=5, n_jobs=2, random_state=42, verbose=-1)
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    p = cross_val_predict(clf, X, y, cv=cv, method="predict_proba")[:, 1]
    clf.fit(X, y)
    gain = pd.Series(clf.booster_.feature_importance("gain"), index=names).sort_values(ascending=False)
    results[variant] = {"pr_auc": float(average_precision_score(y, p)), "f1": float(f1_score(y, (p >= 0.5).astype(int), zero_division=0)), "n_features": int(X.shape[1]), "top_features": gain.head(5).index.tolist()}
with open(ART / "metrics_logs.json", "w", encoding="utf-8") as fh:
    json.dump(results, fh, indent=2)
