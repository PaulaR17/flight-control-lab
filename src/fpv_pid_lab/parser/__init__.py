from __future__ import annotations

from pathlib import Path

import pandas as pd


class BlackboxParserError(RuntimeError):
    pass


class BlackboxLogParser:
    """
    Parses Betaflight Blackbox CSV exports into a normalized DataFrame.

    Notes:
    - Betaflight native .bbl/.bfl parsing is intentionally left as a future adapter.
    - This parser targets CSV exported from Blackbox Explorer or equivalent tooling.
    """

    REQUIRED_COLUMNS = {
        "time_s",
        "throttle",
        "gyro_roll",
        "gyro_pitch",
        "gyro_yaw",
        "setpoint_roll",
        "setpoint_pitch",
        "setpoint_yaw",
    }

    COLUMN_ALIASES = {
        "time": "time_s",
        "time(ms)": "time_ms",
        "rcCommand[3]": "throttle",
        "gyroADC[0]": "gyro_roll",
        "gyroADC[1]": "gyro_pitch",
        "gyroADC[2]": "gyro_yaw",
        "setpoint[0]": "setpoint_roll",
        "setpoint[1]": "setpoint_pitch",
        "setpoint[2]": "setpoint_yaw",
    }

    def parse(self, path: str | Path) -> pd.DataFrame:
        path = Path(path)
        if path.suffix.lower() in {".bbl", ".bfl"}:
            raise BlackboxParserError(
                "Native .bbl/.bfl parsing is not implemented yet. Export to CSV first."
            )

        if path.suffix.lower() != ".csv":
            raise BlackboxParserError("Unsupported file type. Expected .csv export.")

        df = pd.read_csv(path)
        df = self._normalize_columns(df)
        df = self._ensure_time_seconds(df)

        missing = self.REQUIRED_COLUMNS - set(df.columns)
        if missing:
            missing_list = ", ".join(sorted(missing))
            raise BlackboxParserError(f"Missing required columns: {missing_list}")

        keep_cols = sorted(set(df.columns) & (self.REQUIRED_COLUMNS | {"time_ms"}))
        df = df[keep_cols].copy()
        df = df.sort_values("time_s", kind="stable").reset_index(drop=True)
        return df

    def _normalize_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        rename_map = {
            col: self.COLUMN_ALIASES[col]
            for col in df.columns
            if col in self.COLUMN_ALIASES
        }
        if rename_map:
            df = df.rename(columns=rename_map)
        return df

    def _ensure_time_seconds(self, df: pd.DataFrame) -> pd.DataFrame:
        if "time_s" in df.columns:
            return df

        if "time_ms" in df.columns:
            df = df.copy()
            df["time_s"] = df["time_ms"] / 1000.0
            return df

        raise BlackboxParserError("Could not infer time column. Expected time_s or time_ms.")
