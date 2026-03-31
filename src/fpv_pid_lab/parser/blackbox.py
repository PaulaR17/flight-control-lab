from __future__ import annotations
from pathlib import Path
import pandas as pd
from .exceptions import BlackboxParserError

class BlackboxLogParser:
    """Parser for Betaflight Blackbox explorer csv files."""

    COLUMN_NAMES = {
        "gyroADC[0]": "gyro_roll",
        "gyroADC[1]": "gyro_pitch",
        "gyroADC[2]": "gyro_yaw",
        "setpoint[0]": "setpoint_roll",
        "setpoint[1]": "setpoint_pitch",
        "setpoint[2]": "setpoint_yaw",
        "rcCommand[3]": "throttle",
        "time": "time_s",
        "time(ms)": "time_ms",
        "time(us)": "time_us",
    }

    REQUIRED = ["gyro_roll", "gyro_pitch", "gyro_yaw", "throttle", "time_s"]

    def parse(self, path: str | Path) -> pd.DataFrame:
        """loads a blackbox csv, normalizes columns and time axis. 
        args --> path: path to the csv file
        returns --> pd.DataFrame : validated and normalized data
        raises --> BlackboxParserError : if a format is invalid or if required columns are missing"""

        path = Path(path)
        if path.suffix.lower() in {".bbl", ".bfl"}:
            raise BlackboxParserError("Native .bbl/.bfl parsing is not implemented yet. Export to CSV first.")
        
        if path.suffix.lower() != ".csv":
            raise BlackboxParserError(f"Invalid file format: {path.suffix}. Expected a .csv file.")
        try:
            df = pd.read_csv(path)
        except Exception as e:
            raise BlackboxParserError(f"Failed to read CSV: {e}")
        #rename columns to more intuitive names
        df.rename(columns=self.COLUMN_NAMES, inplace=True)
        #time normalization
        df = self._ensure_time_seconds(df)
        #check for required columns
        missing = [col for col in self.REQUIRED if col not in df.columns]
        if missing:
            raise BlackboxParserError(f"Missing required columns: {missing}")
        #sort and return
        setpoint_cols = [c for c in df.columns if c.startswith("setpoint")]
        keep_cols = self.REQUIRED + setpoint_cols
        
        df = df[keep_cols].copy()
        df.sort_values(by="time_s", ascending=True, kind="stable", inplace=True)
        
        return df.reset_index(drop=True)

    def _ensure_time_seconds(self, df: pd.DataFrame) -> pd.DataFrame:
        """Asegura que exista la columna time_s, calculándola desde ms o us si es necesario."""
        if "time_s" in df.columns:
            return df

        if "time_us" in df.columns:
            df["time_s"] = df["time_us"] / 1_000_000.0
        elif "time_ms" in df.columns:
            df["time_s"] = df["time_ms"] / 1_000.0
        else:
            raise BlackboxParserError("Timestamp column not found. Expected 'time(us)' or 'time(ms)'.")
        
        return df