from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

import pandas as pd


class SegmentType(str, Enum):
    HOVER = "hover"
    STEP_RESPONSE = "step_response"
    PROPWASH = "propwash"


@dataclass(slots=True)
class Segment:
    """Represents a contiguous section of flight data."""

    segment_id: str
    segment_type: SegmentType
    start_time_s: float
    end_time_s: float
    data: pd.DataFrame

    @property
    def duration_s(self) -> float:
        return float(max(0.0, self.end_time_s - self.start_time_s))


@dataclass(slots=True)
class AnalysisResult:
    """Container for machine-friendly and human-friendly outputs."""

    source: str
    sample_rate_hz: float
    segments: list[Segment]
    metrics_by_segment: list[dict[str, Any]] = field(default_factory=list)

    def to_json_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "sample_rate_hz": self.sample_rate_hz,
            "segments": [
                {
                    "segment_id": seg.segment_id,
                    "segment_type": seg.segment_type.value,
                    "start_time_s": seg.start_time_s,
                    "end_time_s": seg.end_time_s,
                    "duration_s": seg.duration_s,
                }
                for seg in self.segments
            ],
            "metrics": self.metrics_by_segment,
        }
