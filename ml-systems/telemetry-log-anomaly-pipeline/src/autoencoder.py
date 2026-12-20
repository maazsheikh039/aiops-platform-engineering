import json, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt, mlflow, numpy as np, torch
from numpy.lib.stride_tricks import sliding_window_view
from sklearn.ensemble import IsolationForest
from sklearn.metrics import average_precision_score, roc_auc_score
from torch import nn
from common import ART, EXPERIMENT, TRAIN_END, load_series, split_masks
from features import make_features

torch.manual_seed(42); np.random.seed(42); torch.set_num_threads(2)
WIN, EPOCHS, QUANTILE = 36, 25, 0.995
df, _ = load_series()
v, lab, idx = df["value"].to_numpy(dtype=np.float32), df["label"].to_numpy(dtype=int), df.index
train_pts = (idx < TRAIN_END) & (lab == 0)
mu, sd = float(v[train_pts].mean()), float(max(v[train_pts].std(), 1e-6))
z = (v - mu) / sd
W = sliding_window_view(z, WIN).astype(np.float32)
end_lab, end_t = lab[WIN - 1:], idx[WIN - 1:]
tr_mask = (end_t < TRAIN_END) & (sliding_window_view(lab, WIN).max(axis=1) == 0)
te_mask = end_t >= TRAIN_END

class AE(nn.Module):
    def __init__(self, n=WIN):
        super().__init__()
        self.enc = nn.Sequential(nn.Linear(n, 16), nn.ReLU(), nn.Linear(16, 4))
        self.dec = nn.Sequential(nn.Linear(4, 16), nn.ReLU(), nn.Linear(16, n))
    def forward(self, x):
        return self.dec(self.enc(x))

Xtr = torch.from_numpy(W[tr_mask])
perm = torch.randperm(len(Xtr))
n_val = max(1, len(Xtr) // 10)
Xval, Xfit = Xtr[perm[:n_val]], Xtr[perm[n_val:]]
model, loss_fn = AE(), nn.MSELoss()
opt = torch.optim.Adam(model.parameters(), lr=1e-3)
for _ in range(EPOCHS):
    model.train()
    for b in torch.split(Xfit[torch.randperm(len(Xfit))], 256):
        opt.zero_grad(); loss = loss_fn(model(b), b); loss.backward(); opt.step()

model.eval()
with torch.no_grad():
    err = ((model(torch.from_numpy(W)) - torch.from_numpy(W)) ** 2).mean(dim=1).numpy()
thr = float(np.quantile(err[tr_mask], QUANTILE))

def event_metrics(alarm, labels, times):
    detected = bool((alarm & (labels == 1)).any())
    fa = alarm & (labels == 0)
    episodes = int(((fa[1:]) & (~fa[:-1])).sum() + (fa[0] if len(fa) else 0))
    days = max((times[-1] - times[0]).total_seconds() / 86400.0, 1e-6)
    first = times[np.argmax(alarm & (labels == 1))] if detected else None
    return detected, episodes, episodes / days, first

yt, et, tt = end_lab[te_mask], err[te_mask], end_t[te_mask]
det, ep, fpd, first = event_metrics(et > thr, yt, tt)
ae = {"roc_auc": float(roc_auc_score(yt, et)), "pr_auc": float(average_precision_score(yt, et)), "threshold": thr, "detected": det, "fa_episodes": ep, "fa_per_day": float(fpd), "first_detection": str(first)}

X, y = make_features(df)
m = split_masks(X.index)
iso = IsolationForest(n_estimators=300, contamination="auto", random_state=42, n_jobs=2)
iso.fit(X[m["train"] & (y == 0)])
s_tr = -iso.score_samples(X[m["train"] & (y == 0)])
s_te = -iso.score_samples(X[m["test"]])
iso_thr = float(np.quantile(s_tr, QUANTILE))
y_te = y[m["test"]].to_numpy()
det_i, ep_i, fpd_i, first_i = event_metrics(s_te > iso_thr, y_te, X.index[m["test"]])
isf = {"roc_auc": float(roc_auc_score(y_te, s_te)), "pr_auc": float(average_precision_score(y_te, s_te)), "threshold": iso_thr, "detected": det_i, "fa_episodes": ep_i, "fa_per_day": float(fpd_i), "first_detection": str(first_i)}

fig, ax = plt.subplots(2, 1, figsize=(14, 6), sharex=True)
ax[0].plot(tt, v[WIN - 1:][te_mask], lw=0.6); ax[0].set_title("test: machine temperature")
ax[1].plot(tt, np.maximum(et, 1e-12), lw=0.6); ax[1].axhline(thr, color="r", ls="--"); ax[1].set_yscale("log")
for a in ax:
    a.fill_between(tt, 0, 1, where=(yt == 1), color="red", alpha=0.15, transform=a.get_xaxis_transform())
fig.tight_layout(); fig.savefig(ART / "ae_test_error.png", dpi=90); plt.close(fig)
torch.save(model.state_dict(), ART / "autoencoder.pt")

mlflow.set_experiment(EXPERIMENT)
with mlflow.start_run(run_name="autoencoder-vs-iforest"):
    mlflow.log_params({"window": WIN, "epochs": EPOCHS, "quantile": QUANTILE, "latent_dim": 4})
    mlflow.log_metrics({f"ae_{k}": float(v) for k, v in ae.items() if k not in ("detected", "first_detection")})
    mlflow.log_metrics({f"if_{k}": float(v) for k, v in isf.items() if k not in ("detected", "first_detection")})
    for f in ("ae_test_error.png", "autoencoder.pt"):
        try:
            mlflow.log_artifact(str(ART / f))
        except PermissionError:
            pass
with open(ART / "metrics_unsupervised.json", "w", encoding="utf-8") as fh:
    json.dump({"autoencoder": ae, "isolation_forest": isf}, fh, indent=2, default=str)
