"""Export to ONNX, validate the graph, check parity, benchmark, log and register."""
import argparse, json, os, time
import numpy as np
import onnx
import onnxruntime as ort
import torch
import mlflow
from mlflow.models import infer_signature
from model import WindowAutoencoder

p = argparse.ArgumentParser()
p.add_argument("--model-dir", required=True)
p.add_argument("--registered-name", default="aiops-window-ae")
args = p.parse_args()

torch.set_num_threads(1)
cfg = json.load(open(f"{args.model_dir}/model_config.json"))
model = WindowAutoencoder(cfg["window"], cfg["n_features"], cfg["hidden"], cfg["bottleneck"])
model.load_state_dict(torch.load(f"{args.model_dir}/ae.pt", weights_only=True))
model.eval()

onnx_path = f"{args.model_dir}/ae.onnx"
dummy = torch.zeros(1, cfg["window"], cfg["n_features"])
torch.onnx.export(model, dummy, onnx_path, input_names=["window"], output_names=["reconstruction"], dynamic_axes={"window": {0: "batch"}, "reconstruction": {0: "batch"}}, opset_version=17, do_constant_folding=True)
m = onnx.load(onnx_path)
onnx.checker.check_model(m)

so = ort.SessionOptions(); so.intra_op_num_threads = 1
sess = ort.InferenceSession(onnx_path, sess_options=so, providers=["CPUExecutionProvider"])
X = np.load("data/windows.npz")["X_test"][:512]
with torch.no_grad():
    t_out = model(torch.from_numpy(X)).numpy()
o_out = sess.run(None, {"window": X})[0]
max_diff = float(np.abs(t_out - o_out).max())
assert max_diff < 1e-4, "PARITY FAILURE"

def bench(fn, iters):
    for _ in range(20):
        fn()
    t0 = time.perf_counter()
    for _ in range(iters):
        fn()
    return (time.perf_counter() - t0) / iters * 1000

x1, x256 = X[1:2], X[:256]
tx1, tx256 = torch.from_numpy(x1), torch.from_numpy(x256)
res = {
    "torch_ms_b1": bench(lambda: model(tx1), 2000),
    "ort_ms_b1": bench(lambda: sess.run(None, {"window": x1}), 2000),
    "torch_ms_b256": bench(lambda: model(tx256), 200),
    "ort_ms_b256": bench(lambda: sess.run(None, {"window": x256}), 200),
}

mlflow.set_tracking_uri(os.environ.get("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db"))
with mlflow.start_run(run_id=cfg["run_id"]):
    mlflow.log_metrics({"onnx_max_abs_diff": max_diff, **res})
    mlflow.onnx.log_model(onnx_model=m, artifact_path="onnx_model", signature=infer_signature(X[:5], o_out[:5]), pip_requirements=["onnxruntime==1.18.1", "onnx==1.16.1"], registered_model_name=args.registered_name)
print(f"exported parity={max_diff:.2e} ort_ms_b1={res['ort_ms_b1']:.4f}")
