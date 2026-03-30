# FPV PID Lab - Structured Blackbox Analysis

This project provides a manual, explainable analysis pipeline for Betaflight Blackbox logs.
It intentionally **does not** perform PID tuning yet.

## What It Does

1. Parses Blackbox CSV exports into a normalized data model.
2. Segments flight logs into:
   - hover (steady throttle)
   - step response (sharp stick/setpoint inputs)
   - propwash (throttle drop follow-up windows)
3. Computes per-segment metrics.
4. Produces:
   - machine-readable JSON
   - human-readable text summary

## Segment Metrics

- Hover
  - Gyro noise (RMS)
  - Frequency spectrum (dominant bins from Welch PSD)
- Step response
  - Tracking error (gyro vs setpoint RMS)
  - Overshoot
  - Rise time
- Propwash
  - Oscillation energy after throttle drop
  - Signal decay time

## Installation

```bash
pip install -e .
```

## Usage

```bash
fpv-analyze path/to/blackbox_export.csv --json-out reports/analysis.json --summary-out reports/summary.txt
```

Outputs are also printed to stdout.

## Input Columns

The parser normalizes common Blackbox Explorer export names and expects:

- `time_s` (or `time_ms`)
- `throttle`
- `gyro_roll`, `gyro_pitch`, `gyro_yaw`
- `setpoint_roll`, `setpoint_pitch`, `setpoint_yaw`

## Project Structure

- `src/fpv_pid_lab/parser.py` - log parsing adapter
- `src/fpv_pid_lab/segmentation.py` - flight segment detection
- `src/fpv_pid_lab/features.py` - metric extraction per segment
- `src/fpv_pid_lab/reporting.py` - JSON + text reporting
- `src/fpv_pid_lab/pipeline.py` - orchestration
- `src/fpv_pid_lab/cli.py` - command line interface
- `tests/test_pipeline.py` - synthetic end-to-end validation

## Design For Future Extension

The current architecture is designed to add later without refactoring:

- Rule-based tuning modules consuming the metric JSON
- Scoring system that aggregates segment-level quality signals
- Optimization loops that propose PID/filter parameter candidates

A future `tuners/` package can be added as a new layer that depends on this pipeline output.
