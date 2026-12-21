"""Shared evaluation helpers for anomaly detectors."""
import numpy as np

METRICS = ["cpu", "mem", "latency_ms", "error_rate", "req_rate"]


def point_metrics(y_true, y_pred):
    y_true = np.asarray(y_true).astype(int)
    y_pred = np.asarray(y_pred).astype(int)
    tp = int(((y_true == 1) & (y_pred == 1)).sum())
    fp = int(((y_true == 0) & (y_pred == 1)).sum())
    fn = int(((y_true == 1) & (y_pred == 0)).sum())
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
    }


def events(y_true):
    """Return (start, end) index pairs of contiguous anomaly runs."""
    y = np.asarray(y_true).astype(int)
    diff = np.diff(np.concatenate([[0], y, [0]]))
    return list(zip(np.where(diff == 1)[0], np.where(diff == -1)[0]))


def event_recall(y_true, y_pred):
    """An incident counts as detected if at least one of its minutes is flagged."""
    y_pred = np.asarray(y_pred).astype(bool)
    evs = events(y_true)
    detected = sum(1 for s, e in evs if y_pred[s:e].any())
    return detected, len(evs)


def report(name, y_true, y_pred):
    m = point_metrics(y_true, y_pred)
    det, tot = event_recall(y_true, y_pred)
    m.update(events_detected=int(det), events_total=int(tot))
    print(
        f"{name:<26} P={m['precision']:.3f} R={m['recall']:.3f} F1={m['f1']:.3f} "
        f"events={det}/{tot} tp={m['tp']} fp={m['fp']} fn={m['fn']}"
    )
    return m


def make_payload(df, end_idx, n=16):
    """Build an API payload of the n metric points ending at end_idx (inclusive)."""
    rows = df.iloc[end_idx - n + 1:end_idx + 1]
    return {
        "points": [
            {
                "timestamp": r.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                **{m: float(getattr(r, m)) for m in METRICS},
            }
            for r in rows.itertuples()
        ]
    }
