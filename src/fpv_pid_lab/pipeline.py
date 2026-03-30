from __future__ import annotations

from pathlib import Path

import numpy as np

from .features import extract_segment_metrics
from .models import AnalysisResult
from .parser import BlackboxLogParser
from .segmentation import FlightSegmenter, SegmentationConfig


def estimate_sample_rate_hz(time_s: np.ndarray) -> float:
    if len(time_s) < 2:
        return 0.0
    dt = np.diff(time_s)
    dt = dt[dt > 0]
    if len(dt) == 0:
        return 0.0
    return float(1.0 / np.median(dt))


def run_analysis(
    input_path: str | Path,
    segmentation_config: SegmentationConfig | None = None,
) -> AnalysisResult:
    parser = BlackboxLogParser()
    df = parser.parse(input_path)

    sample_rate_hz = estimate_sample_rate_hz(df["time_s"].to_numpy())
    segmenter = FlightSegmenter(segmentation_config)
    segments = segmenter.segment(df)

    result = AnalysisResult(
        source=str(input_path),
        sample_rate_hz=sample_rate_hz,
        segments=segments,
    )
    result.metrics_by_segment = [
        extract_segment_metrics(segment, sample_rate_hz) for segment in segments
    ]
    return result
