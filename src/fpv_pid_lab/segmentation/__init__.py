from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from ..models import Segment, SegmentType


@dataclass(slots=True)
class SegmentationConfig:
    hover_window_s: float = 0.5
    hover_throttle_std_max: float = 0.03
    hover_throttle_min: float = 0.25
    hover_throttle_max: float = 0.65
    step_setpoint_rate_threshold: float = 200.0
    throttle_drop_threshold_per_s: float = -1.2
    min_segment_duration_s: float = 0.15
    propwash_followup_s: float = 0.5


class FlightSegmenter:
    def __init__(self, config: SegmentationConfig | None = None) -> None:
        self.config = config or SegmentationConfig()

    def segment(self, df: pd.DataFrame) -> list[Segment]:
        if len(df) < 3:
            return []

        dt = np.median(np.diff(df["time_s"].to_numpy()))
        sample_rate_hz = float(1.0 / dt) if dt > 0 else 0.0
        if sample_rate_hz <= 0:
            return []

        segments: list[Segment] = []
        segments.extend(self._find_hover_segments(df, sample_rate_hz))
        segments.extend(self._find_step_segments(df, sample_rate_hz))
        segments.extend(self._find_propwash_segments(df, sample_rate_hz))
        segments.sort(key=lambda s: s.start_time_s)
        return segments

    def _find_hover_segments(self, df: pd.DataFrame, sample_rate_hz: float) -> list[Segment]:
        cfg = self.config
        window_samples = max(3, int(round(cfg.hover_window_s * sample_rate_hz)))

        throttle = df["throttle"].to_numpy()
        rolling_std = pd.Series(throttle).rolling(window_samples, center=True).std()
        is_steady = rolling_std.fillna(np.inf).to_numpy() <= cfg.hover_throttle_std_max
        in_band = (throttle >= cfg.hover_throttle_min) & (throttle <= cfg.hover_throttle_max)
        mask = is_steady & in_band
        return self._segments_from_mask(df, mask, SegmentType.HOVER, "hover")

    def _find_step_segments(self, df: pd.DataFrame, sample_rate_hz: float) -> list[Segment]:
        cfg = self.config
        t = df["time_s"].to_numpy()
        setpoint_cols = ["setpoint_roll", "setpoint_pitch", "setpoint_yaw"]
        setpoint = df[setpoint_cols].to_numpy()
        dt = np.gradient(t)
        dt[dt <= 0] = np.median(dt[dt > 0]) if np.any(dt > 0) else 1.0 / sample_rate_hz

        setpoint_rate = np.linalg.norm(np.gradient(setpoint, axis=0) / dt[:, None], axis=1)
        mask = setpoint_rate >= cfg.step_setpoint_rate_threshold

        # Expand around detected stick impulse to capture response tail.
        pad = max(1, int(round(0.2 * sample_rate_hz)))
        mask = self._dilate(mask, pad)
        return self._segments_from_mask(df, mask, SegmentType.STEP_RESPONSE, "step")

    def _find_propwash_segments(self, df: pd.DataFrame, sample_rate_hz: float) -> list[Segment]:
        cfg = self.config
        t = df["time_s"].to_numpy()
        throttle = df["throttle"].to_numpy()
        dt = np.gradient(t)
        dt[dt <= 0] = np.median(dt[dt > 0]) if np.any(dt > 0) else 1.0 / sample_rate_hz

        throttle_rate = np.gradient(throttle) / dt
        drop_events = np.where(throttle_rate <= cfg.throttle_drop_threshold_per_s)[0]

        mask = np.zeros(len(df), dtype=bool)
        followup_samples = max(1, int(round(cfg.propwash_followup_s * sample_rate_hz)))
        for idx in drop_events:
            end = min(len(df), idx + followup_samples)
            mask[idx:end] = True

        return self._segments_from_mask(df, mask, SegmentType.PROPWASH, "propwash")

    def _segments_from_mask(
        self,
        df: pd.DataFrame,
        mask: np.ndarray,
        segment_type: SegmentType,
        prefix: str,
    ) -> list[Segment]:
        cfg = self.config
        segments: list[Segment] = []
        starts, ends = self._contiguous_regions(mask)
        for i, (s, e) in enumerate(zip(starts, ends), start=1):
            seg_df = df.iloc[s:e].copy()
            if seg_df.empty:
                continue
            start_t = float(seg_df["time_s"].iloc[0])
            end_t = float(seg_df["time_s"].iloc[-1])
            if end_t - start_t < cfg.min_segment_duration_s:
                continue
            segments.append(
                Segment(
                    segment_id=f"{prefix}_{i:03d}",
                    segment_type=segment_type,
                    start_time_s=start_t,
                    end_time_s=end_t,
                    data=seg_df,
                )
            )
        return segments

    @staticmethod
    def _contiguous_regions(mask: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        idx = np.flatnonzero(mask)
        if len(idx) == 0:
            return np.array([], dtype=int), np.array([], dtype=int)
        splits = np.where(np.diff(idx) > 1)[0] + 1
        groups = np.split(idx, splits)
        starts = np.array([g[0] for g in groups], dtype=int)
        ends = np.array([g[-1] + 1 for g in groups], dtype=int)
        return starts, ends

    @staticmethod
    def _dilate(mask: np.ndarray, radius: int) -> np.ndarray:
        if radius <= 0:
            return mask
        out = mask.copy()
        for shift in range(1, radius + 1):
            out[:-shift] |= mask[shift:]
            out[shift:] |= mask[:-shift]
        return out
