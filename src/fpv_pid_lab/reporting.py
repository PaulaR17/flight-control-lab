from __future__ import annotations

import json
from pathlib import Path

from .models import AnalysisResult


def write_json_report(result: AnalysisResult, output_path: str | Path) -> None:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    payload = result.to_json_dict()
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def render_human_summary(result: AnalysisResult) -> str:
    lines: list[str] = []
    lines.append("FPV Flight Analysis Summary")
    lines.append(f"Source: {result.source}")
    lines.append(f"Sample rate: {result.sample_rate_hz:.2f} Hz")
    lines.append(f"Segments analyzed: {len(result.metrics_by_segment)}")
    lines.append("")

    for metric in result.metrics_by_segment:
        seg_type = metric.get("segment_type", "unknown")
        seg_id = metric.get("segment_id", "n/a")
        lines.append(f"[{seg_id}] {seg_type}")

        if seg_type == "hover":
            lines.append(f"  gyro_noise_rms: {metric.get('gyro_noise_rms', 0.0):.4f}")
            dominant = metric.get("frequency_spectrum", {}).get("dominant_bins", [])
            if dominant:
                top = dominant[0]
                lines.append(
                    "  dominant_frequency: "
                    f"{top.get('frequency_hz', 0.0):.1f} Hz "
                    f"(power={top.get('power', 0.0):.4e})"
                )

        elif seg_type == "step_response":
            lines.append(
                f"  tracking_error_rms: {metric.get('tracking_error_rms', 0.0):.4f}"
            )
            lines.append(f"  overshoot: {metric.get('overshoot', 0.0):.4f}")
            lines.append(f"  rise_time_s: {metric.get('rise_time_s')}")

        elif seg_type == "propwash":
            lines.append(
                f"  oscillation_energy: {metric.get('oscillation_energy', 0.0):.4f}"
            )
            lines.append(f"  signal_decay_time_s: {metric.get('signal_decay_time_s')}")

        lines.append("")

    return "\n".join(lines).strip() + "\n"
