import app.metrics as metrics


def reset_metrics() -> None:
    metrics.REQUEST_LATENCIES.clear()
    metrics.REQUEST_COSTS.clear()
    metrics.REQUEST_TOKENS_IN.clear()
    metrics.REQUEST_TOKENS_OUT.clear()
    metrics.QUALITY_SCORES.clear()
    metrics.ERRORS.clear()
    metrics.TRAFFIC = 0


def test_percentile_basic() -> None:
    assert metrics.percentile([100, 200, 300, 400], 50) == 200.0


def test_percentile_uses_nearest_rank_for_high_percentiles() -> None:
    assert metrics.percentile([100, 200, 300, 400], 95) == 400.0
    assert metrics.percentile([], 99) == 0.0


def test_percentile_rejects_invalid_percentile() -> None:
    try:
        metrics.percentile([100], 101)
    except ValueError as exc:
        assert "between 0 and 100" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("invalid percentile must raise ValueError")


def test_snapshot_contains_all_dashboard_measurements() -> None:
    reset_metrics()
    metrics.record_request(100, 0.01, 10, 20, 0.8)
    metrics.record_request(300, 0.02, 30, 40, 1.0)
    metrics.record_error("TimeoutError")

    assert metrics.snapshot() == {
        "traffic": 2,
        "latency_p50": 100.0,
        "latency_p95": 300.0,
        "latency_p99": 300.0,
        "avg_cost_usd": 0.015,
        "total_cost_usd": 0.03,
        "tokens_in_total": 40,
        "tokens_out_total": 60,
        "error_total": 1,
        "error_rate_pct": 50.0,
        "error_breakdown": {"TimeoutError": 1},
        "quality_avg": 0.9,
    }
