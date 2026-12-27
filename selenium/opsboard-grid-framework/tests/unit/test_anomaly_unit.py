import pytest
from framework.anomaly import zscore_anomalies


def test_no_anomalies_in_steady_series():
    vals = [0.8, 0.82, 0.79, 0.81, 0.8, 0.83, 0.78, 0.81, 0.8, 0.82, 0.81, 0.79]
    assert zscore_anomalies(vals, window=10, threshold=3.0) == []


def test_flags_spike_after_window():
    vals = [1.0] * 10 + [5.0, 1.0]
    assert zscore_anomalies(vals, window=10, threshold=3.0) == [10]


def test_std_zero_flags_only_when_different():
    vals = [1.0] * 10 + [1.0, 2.5, 1.0]
    assert zscore_anomalies(vals, window=10, threshold=3.0) == [11]


def test_short_series_returns_empty():
    assert zscore_anomalies([1.0] * 10, window=10, threshold=3.0) == []


def test_invalid_window_raises():
    with pytest.raises(ValueError):
        zscore_anomalies([1.0, 2.0], window=0)
