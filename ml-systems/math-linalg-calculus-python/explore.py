"""Task 1: explore the data and validate the from-scratch standardiser."""
import numpy as np
from sklearn.preprocessing import StandardScaler as SkScaler
from common import load, Standardizer, FEATURES

tr, va = load("train"), load("val")
print("train shape:", tr.shape)
print(tr["category_name"].value_counts().to_string(), "\n")
print(tr[FEATURES].describe().T[["mean", "std", "min", "max"]].round(2).to_string(), "\n")
print("Correlation (normal rows only):")
print(tr.loc[tr.category == 0, FEATURES].corr().round(2).to_string())

Xtr, Xva = tr[FEATURES].to_numpy(float), va[FEATURES].to_numpy(float)
sc = Standardizer().fit(Xtr)
Ztr, Zva = sc.transform(Xtr), sc.transform(Xva)
diff = np.abs(Ztr - SkScaler().fit(Xtr).transform(Xtr)).max()
print(f"\nmax |ours - sklearn| on train z-scores: {diff:.2e}")
print("train z mean (should be 0):", np.round(Ztr.mean(0), 6))
print("train z std (should be 1):", np.round(Ztr.std(0), 6))
print("val z mean (NOT exactly 0: scaler was fitted on train):", np.round(Zva.mean(0), 3))
