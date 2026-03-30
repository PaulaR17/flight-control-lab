from __future__ import annotations

import numpy as np
from scipy.signal import welch

from ..models import Segment, SegmentType


def extract_segment_metrics(segment: Segment, sample_rate_hz: float) -> dict:
    if segment.segment_type == SegmentType.HOVER:
        return _hover_metrics(segment, sample_rate_hz)
    if segment.segment_type == SegmentType.STEP_RESPONSE:
        return _step_response_metrics(segment)
    if segment.segment_type == SegmentType.PROPWASH:
        return _propwash_metrics(segment)
    raise ValueError(f"Unsupported segment type: {segment.segment_type}")


def _hover_metrics(segment: Segment, sample_rate_hz: float) -> dict:
    gyro = segment.data[["gyro_roll", "gyro_pitch", "gyro_yaw"]].to_numpy(dtype=float)
    rms_per_axis = np.sqrt(np.mean(np.square(gyro), axis=0))
    gyro_noise_rms = float(np.mean(rms_per_axis))

    merged_signal = np.linalg.norm(gyro, axis=1)
    nperseg = min(len(merged_signal), 256)
    if nperseg < 8:
        freqs = np.array([])
        power = np.array([])
    else:
        freqs, power = welch(merged_signal, fs=sample_rate_hz, nperseg=nperseg)

    top_k = 5
    if len(power) > 0:
        order = np.argsort(power)[-top_k:][::-1]
        dominant = [
            {
                "frequency_hz": float(freqs[i]),
                "power": float(power[i]),
            }
            for i in order
        ]
    else:
        dominant = []

    return {
        "segment_id": segment.segment_id,
        "segment_type": segment.segment_type.value,
        "gyro_noise_rms": gyro_noise_rms,
        "frequency_spectrum": {
            "dominant_bins": dominant,
            "n_bins": int(len(freqs)),
        },
    }


def _step_response_metrics(segment: Segment) -> dict:
    df = segment.data
    t = df["time_s"].to_numpy(dtype=float)
    gyro = df[["gyro_roll", "gyro_pitch", "gyro_yaw"]].to_numpy(dtype=float)
    setpoint = df[["setpoint_roll", "setpoint_pitch", "setpoint_yaw"]].to_numpy(dtype=float)

    error = setpoint - gyro
    tracking_error_rms = float(np.sqrt(np.mean(np.square(error))))

    set_mag = np.linalg.norm(setpoint, axis=1)
    gyro_mag = np.linalg.norm(gyro, axis=1)
    final_target = float(np.median(set_mag[-max(3, len(set_mag) // 5) :]))

    if final_target <= 1e-9:
        overshoot = 0.0
    else:
        overshoot = float(max(0.0, (np.max(gyro_mag) - final_target) / final_target))

    rise_time_s = _estimate_rise_time(t, gyro_mag, final_target)

    return {
        "segment_id": segment.segment_id,
        "segment_type": segment.segment_type.value,
        "tracking_error_rms": tracking_error_rms,
        "overshoot": overshoot,
        "rise_time_s": rise_time_s,
    }


def _propwash_metrics(segment: Segment) -> dict:
    df = segment.data
    t = df["time_s"].to_numpy(dtype=float)
    gyro = df[["gyro_roll", "gyro_pitch", "gyro_yaw"]].to_numpy(dtype=float)
    mag = np.linalg.norm(gyro, axis=1)

    baseline_n = min(5, len(mag))
    baseline = float(np.median(mag[:baseline_n])) if baseline_n else 0.0
    residual = np.maximum(0.0, mag - baseline)

    if len(t) > 1:
        osc_energy = float(np.trapezoid(np.square(residual), t))
    else:
        osc_energy = 0.0

    decay_time_s = _estimate_decay_time(t, residual, threshold_ratio=0.1)

    return {
        "segment_id": segment.segment_id,
        "segment_type": segment.segment_type.value,
        "oscillation_energy": osc_energy,
        "signal_decay_time_s": decay_time_s,
    }


def _estimate_rise_time(t: np.ndarray, response: np.ndarray, final_target: float) -> float | None:
    if len(t) < 2 or final_target <= 1e-9:
        return None
    start_level = 0.1 * final_target
    end_level = 0.9 * final_target

    i_start = np.where(response >= start_level)[0]
    i_end = np.where(response >= end_level)[0]
    if len(i_start) == 0 or len(i_end) == 0:
        return None

    start_idx = int(i_start[0])
    end_idx = int(i_end[0])
    if end_idx < start_idx:
        return None
    return float(t[end_idx] - t[start_idx])


def _estimate_decay_time(t: np.ndarray, signal: np.ndarray, threshold_ratio: float) -> float | None:
    if len(t) < 2 or len(signal) == 0:
        return None
    peak = float(np.max(signal))
    if peak <= 1e-9:
        return 0.0

    threshold = threshold_ratio * peak
    below = np.where(signal <= threshold)[0]
    if len(below) == 0:
        return None

    first = int(below[0])
    return float(max(0.0, t[first] - t[0]))
