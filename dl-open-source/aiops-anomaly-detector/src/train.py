"""Train the window autoencoder and track the run in MLflow."""
import argparse, json, os, random, time
import numpy as np
import torch
import mlflow
from torch import nn
from torch.utils.data import DataLoader, TensorDataset
from model import WindowAutoencoder

p = argparse.ArgumentParser()
p.add_argument("--model-dir", required=True)
p.add_argument("--run-name", default="ae")
p.add_argument("--epochs", type=int, default=25)
p.add_argument("--batch-size", type=int, default=64)
p.add_argument("--lr", type=float, default=1e-3)
p.add_argument("--hidden", type=int, default=64)
p.add_argument("--bottleneck", type=int, default=16)
p.add_argument("--seed", type=int, default=42)
args = p.parse_args()

random.seed(args.seed); np.random.seed(args.seed); torch.manual_seed(args.seed)
torch.set_num_threads(int(os.environ.get("TORCH_THREADS", "2")))

data = np.load("data/windows.npz")
X_train = torch.from_numpy(data["X_train"])
X_val = torch.from_numpy(data["X_val"])
window, n_features = X_train.shape[1], X_train.shape[2]

g = torch.Generator().manual_seed(args.seed)
loader = DataLoader(TensorDataset(X_train), batch_size=args.batch_size, shuffle=True, generator=g)
model = WindowAutoencoder(window, n_features, args.hidden, args.bottleneck)
opt = torch.optim.Adam(model.parameters(), lr=args.lr)
loss_fn = nn.MSELoss()
n_params = sum(p.numel() for p in model.parameters())

mlflow.set_tracking_uri(os.environ.get("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db"))
mlflow.set_experiment("aiops-anomaly-ae")
t0 = time.perf_counter()

with mlflow.start_run(run_name=args.run_name) as run:
    mlflow.log_params({**vars(args), "n_params": n_params, "torch_version": torch.__version__, "window": window})
    for epoch in range(1, args.epochs + 1):
        model.train()
        total = 0.0
        for (xb,) in loader:
            opt.zero_grad()
            loss = loss_fn(model(xb), xb)
            loss.backward()
            opt.step()
            total += loss.item() * xb.size(0)
        train_loss = total / len(X_train)
        model.eval()
        with torch.no_grad():
            val_loss = loss_fn(model(X_val), X_val).item()
        mlflow.log_metrics({"train_loss": train_loss, "val_loss": val_loss}, step=epoch)
        if epoch == 1 or epoch % 5 == 0:
            print(f"epoch {epoch:3d} train_loss={train_loss:.4f} val_loss={val_loss:.4f}")

    os.makedirs(args.model_dir, exist_ok=True)
    torch.save(model.state_dict(), f"{args.model_dir}/ae.pt")
    cfg = {"run_id": run.info.run_id, "window": window, "n_features": n_features, "hidden": args.hidden, "bottleneck": args.bottleneck, "seed": args.seed, "val_loss": val_loss}
    with open(f"{args.model_dir}/model_config.json", "w") as f:
        json.dump(cfg, f, indent=2)
    mlflow.log_artifact(f"{args.model_dir}/ae.pt")
    mlflow.log_artifact(f"{args.model_dir}/model_config.json")
    mlflow.log_metric("train_seconds", time.perf_counter() - t0)
