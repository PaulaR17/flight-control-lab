from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from fpv_pid_lab.pipeline import run_analysis


def _make_synthetic_log(path: Path) -> None:
    fs = 500.0
    duration_s = 4.0
    t = np.arange(0.0, duration_s, 1.0 / fs)

    throttle = np.full_like(t, 0.45)
    set_roll = np.zeros_like(t)
    set_pitch = np.zeros_like(t)
    set_yaw = np.zeros_like(t)

    # Step input around 1.0s
    step_start = int(1.0 * fs)
    step_end = int(1.5 * fs)
    set_roll[step_start:step_end] = 150.0

    # Propwash-style throttle drop around 2.3s
    drop_idx = int(2.3 * fs)
    throttle[drop_idx : drop_idx + int(0.15 * fs)] = np.linspace(
        0.45, 0.15, int(0.15 * fs)
    )

    gyro_roll = np.zeros_like(t)
    gyro_pitch = np.zeros_like(t)
    gyro_yaw = np.zeros_like(t)

    # Hover noise
    rng = np.random.default_rng(42)
    gyro_roll += rng.normal(0.0, 2.0, size=len(t))
    gyro_pitch += rng.normal(0.0, 1.5, size=len(t))
    gyro_yaw += rng.normal(0.0, 1.0, size=len(t))

    # Step response dynamics: rise + slight overshoot
    rise = np.linspace(0, 170, step_end - step_start)
    gyro_roll[step_start:step_end] += rise

    # Propwash oscillation after drop
    pw_end = min(len(t), drop_idx + int(0.5 * fs))
    pw_t = t[: pw_end - drop_idx]
    gyro_pitch[drop_idx:pw_end] += 40.0 * np.exp(-12 * pw_t) * np.sin(2 * np.pi * 80 * pw_t)

    df = pd.DataFrame(
        {
            "time_s": t,
            "throttle": throttle,
            "gyro_roll": gyro_roll,
            "gyro_pitch": gyro_pitch,
            "gyro_yaw": gyro_yaw,
            "setpoint_roll": set_roll,
            "setpoint_pitch": set_pitch,
            "setpoint_yaw": set_yaw,
        }
    )
    df.to_csv(path, index=False)


def test_pipeline_outputs_expected_segments_and_metrics(tmp_path: Path) -> None:
    csv_path = tmp_path / "synthetic_blackbox.csv"
    _make_synthetic_log(csv_path)

    result = run_analysis(csv_path)

    assert result.sample_rate_hz > 400
    assert len(result.metrics_by_segment) > 0

    segment_types = {m["segment_type"] for m in result.metrics_by_segment}
    assert "hover" in segment_types
    assert "step_response" in segment_types
    assert "propwash" in segment_types

    hover_metrics = [m for m in result.metrics_by_segment if m["segment_type"] == "hover"]
    assert hover_metrics[0]["gyro_noise_rms"] >= 0.0
    assert "frequency_spectrum" in hover_metrics[0]

    step_metrics = [m for m in result.metrics_by_segment if m["segment_type"] == "step_response"]
    assert step_metrics[0]["tracking_error_rms"] >= 0.0
    assert step_metrics[0]["overshoot"] >= 0.0

    propwash_metrics = [m for m in result.metrics_by_segment if m["segment_type"] == "propwash"]
    assert propwash_metrics[0]["oscillation_energy"] >= 0.0
