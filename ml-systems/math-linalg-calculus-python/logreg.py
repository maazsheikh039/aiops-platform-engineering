"""Task 3: logistic regression from first principles."""
import argparse
import json
import warnings
import numpy as np
from common import load, Standardizer, add_bias, sigmoid, FEATURES, MODELS, REPORTS


def penalty_mask(d):
    m = np.ones(d)
    m[0] = 0.0
    return m


def loss(w, X, y, lam):
    """Mean binary cross-entropy + (lam/2)*||w[1:]||^2 using np.logaddexp."""
    z = X @ w
    data = np.mean(np.logaddexp(0.0, z) - y * z)
    reg = 0.5 * lam * np.sum((penalty_mask(len(w)) * w) ** 2)
    return float(data + reg)


def gradient(w, X, y, lam):
    """(1/n) X^T (sigmoid(Xw) - y) + lam * penalty_mask * w."""
    p = sigmoid(X @ w)
    return X.T @ (p - y) / X.shape[0] + lam * penalty_mask(len(w)) * w


def numerical_gradient(f, w, eps=1e-5):
    """Central differences: g_j = (f(w + eps*e_j) - f(w - eps*e_j)) / (2*eps)."""
    base = np.asarray(w, dtype=float)
    g = np.zeros_like(base)
    for j in range(len(base)):
        e = np.zeros_like(base)
        e[j] = eps
        g[j] = (f(base + e) - f(base - e)) / (2.0 * eps)
    return g


def grad_check(X, y, lam, seed=0):
    rng = np.random.default_rng(seed)
    w = rng.normal(0, 0.5, X.shape[1])
    g_a = gradient(w, X, y, lam)
    g_n = numerical_gradient(lambda v: loss(v, X, y, lam), w)
    return float(np.linalg.norm(g_a - g_n) / (np.linalg.norm(g_a) + np.linalg.norm(g_n)))


def predict_proba(w, X):
    return sigmoid(X @ w)


def fit(X, y, lam=0.01, iters=20000, tol=1e-8):
    """Full-batch gradient descent with Hessian curvature bound L = 0.25 * lam_max(X^T X / n) + lam."""
    n, d = X.shape
    L = 0.25 * np.linalg.eigvalsh(X.T @ X / n).max() + lam
    lr = 1.0 / L
    w = np.zeros(d)
    gnorm = np.inf
    t = 0
    for t in range(1, iters + 1):
        g = gradient(w, X, y, lam)
        gnorm = float(np.linalg.norm(g))
        if gnorm < tol:
            break
        w = w - lr * g
    return w, {"iterations": t, "lr": lr, "grad_norm": gnorm, "loss": loss(w, X, y, lam)}


def prepare(df, scaler=None):
    X_raw = df[FEATURES].to_numpy(float)
    if scaler is None:
        scaler = Standardizer().fit(X_raw)
    return add_bias(scaler.transform(X_raw)), df["incident"].to_numpy(float), scaler


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lam", type=float, default=0.01)
    args = ap.parse_args()

    tr, va = load("train"), load("val")
    Xtr, ytr, sc = prepare(tr)
    Xva, yva, _ = prepare(va, sc)

    rel = grad_check(Xtr[:200], ytr[:200], args.lam)
    print(f"gradient check relative error: {rel:.2e} -> {'PASS' if rel < 1e-6 else 'FAIL'}")

    w, info = fit(Xtr, ytr, args.lam)
    print(
        f"GD finished: iterations={info['iterations']} lr={info['lr']:.4f} "
        f"grad_norm={info['grad_norm']:.2e} loss={info['loss']:.5f}"
    )

    from sklearn.exceptions import ConvergenceWarning
    from sklearn.linear_model import LogisticRegression

    n = Xtr.shape[0]
    sk = LogisticRegression(C=1.0 / (args.lam * n), tol=1e-10, max_iter=10000)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ConvergenceWarning)
        sk.fit(Xtr[:, 1:], ytr)
    w_sk = np.concatenate([sk.intercept_, sk.coef_.ravel()])
    d_sk = float(np.abs(w - w_sk).max())
    print(f"max |w_ours - w_sklearn| = {d_sk:.2e}")

    print(f"\n{'parameter':16s} {'ours':>9s} {'sklearn':>9s}")
    for name, a, b in zip(["bias"] + FEATURES, w, w_sk):
        print(f"{name:16s} {a:9.4f} {b:9.4f}")

    acc = float(np.mean((predict_proba(w, Xva) >= 0.5) == yva))
    print(f"\nvalidation accuracy @0.5 = {acc:.4f}")

    MODELS.mkdir(exist_ok=True)
    REPORTS.mkdir(exist_ok=True)
    np.savez(MODELS / "logreg.npz", w=w, mean=sc.mean_, std=sc.std_, lam=args.lam)
    report = {
        "grad_check_rel_error": rel,
        "iterations": info["iterations"],
        "train_loss": info["loss"],
        "max_diff_sklearn": d_sk,
        "val_accuracy": acc,
    }
    (REPORTS / "logreg.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
