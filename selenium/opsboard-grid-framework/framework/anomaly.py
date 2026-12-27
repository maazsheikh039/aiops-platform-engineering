"""Rolling z-score anomaly detection for synthetic journey timings."""
import math


def zscore_anomalies(values, window=10, threshold=3.0):
    """Return indices i >= window where |x_i - mean| / std > threshold.

    For each index i starting at `window`, mean and population standard
    deviation are computed over values[i - window : i].
    If std == 0, flag only when value != mean.
    """
    if window < 1:
        raise ValueError("window must be >= 1")

    seq = list(values)
    flags = []
    for i in range(window, len(seq)):
        prev = seq[i - window : i]
        mean = sum(prev) / window
        variance = sum((v - mean) ** 2 for v in prev) / window
        std = math.sqrt(variance)
        val = seq[i]

        if std == 0.0:
            is_anomaly = val != mean
        else:
            is_anomaly = abs(val - mean) / std > threshold

        if is_anomaly:
            flags.append(i)
    return flags
