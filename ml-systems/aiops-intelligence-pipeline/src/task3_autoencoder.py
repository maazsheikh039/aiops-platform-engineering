#!/usr/bin/env python3
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aiops_eval import report, METRICS
from ae_core import train_one_epoch, pick_threshold

torch.manual_seed(42)
np.random.seed(42)
torch.set_num_threads(2)

ROOT = Path(__file__).resolve().parent.parent
TRAIN_ROWS, W, EPOCHS, BATCH, CHOSEN_PCT = 7200, 10, 20, 128, 97

df = pd.read_csv(ROOT / "data/metrics.csv", parse_dates=["timestamp"])
raw = df[METRICS].to_numpy(dtype=np.float32)
mu = raw[:TRAIN_ROWS].mean(axis=0)
sigma = raw[:TRAIN_ROWS].std(axis=0) + 1e-6
Xn = ((raw - mu) / sigma).astype(np.float32)


def windows(arr, w):
    v = np.lib.stride_tricks.sliding_window_view(arr, (w, arr.shape[1]))
    return v.reshape(-1, w * arr.shape[1]).copy()


train_win = windows(Xn[:TRAIN_ROWS], W)
test_win = windows(Xn[TRAIN_ROWS - W + 1:], W)
y_test = df["is_anomaly"].to_numpy()[TRAIN_ROWS:]
assert len(test_win) == len(y_test)
print(f"train windows={train_win.shape} test windows={test_win.shape}")


class AE(nn.Module):
    def __init__(self, d):
        super().__init__()
        self.encoder = nn.Sequential(nn.Linear(d, 32), nn.ReLU(), nn.Linear(32, 8), nn.ReLU())
        self.decoder = nn.Sequential(nn.Linear(8, 32), nn.ReLU(), nn.Linear(32, d))

    def forward(self, x):
        return self.decoder(self.encoder(x))


model = AE(train_win.shape[1])
opt = torch.optim.Adam(model.parameters(), lr=1e-3)
loss_fn = nn.MSELoss()
loader = DataLoader(TensorDataset(torch.from_numpy(train_win)), batch_size=BATCH, shuffle=True)

losses = []
for epoch in range(1, EPOCHS + 1):
    losses.append(train_one_epoch(model, loader, opt, loss_fn))
    if epoch == 1 or epoch % 5 == 0:
        print(f"epoch {epoch:2d} loss={losses[-1]:.4f}")


def recon_error(arr):
    model.eval()
    with torch.no_grad():
        x = torch.from_numpy(arr)
        return ((model(x) - x) ** 2).mean(dim=1).numpy()


train_err, test_err = recon_error(train_win), recon_error(test_win)
print("\nThreshold sweep (percentile of training reconstruction error):")
res = {}
for pct in [95, 97, 99]:
    thr = pick_threshold(train_err, pct)
    res[pct] = (thr, report(f"autoencoder p{pct}", y_test, test_err > thr))

i = int(np.argmax(test_err))
x = torch.from_numpy(test_win[i:i + 1])
with torch.no_grad():
    per_signal = ((model(x) - x) ** 2).numpy().reshape(W, len(METRICS)).sum(axis=0)
ranking = sorted(zip(METRICS, per_signal), key=lambda kv: kv[1], reverse=True)
print(f"\nWorst window ends {df.timestamp.iloc[TRAIN_ROWS + i]} (true type: {df.anomaly_type.iloc[TRAIN_ROWS + i]})")
for m, v in ranking:
    print(f"  {m:<11} contribution={v:9.2f}")

thr, chosen = res[CHOSEN_PCT]
torch.save(
    {"state_dict": model.state_dict(), "mu": mu.tolist(), "sigma": sigma.tolist(), "window": W, "threshold": thr},
    ROOT / "models/autoencoder.pt",
)
with open(ROOT / "reports/ae_metrics.json", "w") as fh:
    json.dump({**chosen, "percentile": CHOSEN_PCT, "threshold": thr, "losses": [round(l, 5) for l in losses]}, fh, indent=2)

ifm = json.load(open(ROOT / "reports/iforest_metrics.json"))
print(f"\nComparison  IForest F1={ifm['f1']:.3f}  Autoencoder (p{CHOSEN_PCT}) F1={chosen['f1']:.3f}")
