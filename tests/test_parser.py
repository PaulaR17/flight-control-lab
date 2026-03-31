import pytest
import pandas as pd
from fpv_pid_lab.parser import BlackboxLogParser, BlackboxParserError

@pytest.fixture
def parser():
    return BlackboxLogParser()

def test_parser_unsupported_format(tmp_path, parser):
    """check if the parser raises error for non-CSV files."""
    p = tmp_path / "test.txt"
    p.write_text("dummy")
    with pytest.raises(BlackboxParserError, match="Invalid file format"):
        parser.parse(p)

def test_parser_missing_columns(tmp_path, parser):
    """check if the parser raises error when mandatory columns are missing."""
    p = tmp_path / "data.csv"
    p.write_text("time,other_data\n0,1")
    with pytest.raises(BlackboxParserError, match="Missing required columns"):
        parser.parse(p)

def test_parser_successful_parse(tmp_path, parser):
    """check if parsing and time normalization work correctly."""
    p = tmp_path / "valid.csv"
    content = "time(us),gyroADC[0],gyroADC[1],gyroADC[2],rcCommand[3]\n1000000,0,0,0,1500"
    p.write_text(content)
    df = parser.parse(p)
    assert df["time_s"].iloc[0] == 1.0
    assert "gyro_roll" in df.columns