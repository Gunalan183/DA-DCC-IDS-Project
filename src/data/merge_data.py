"""
Merge per-device TON_IoT CSV files into one frame with a `device` column.

Paper §III-A / §VI-D: "Our merge script concatenates per-device CSVs
row-wise and stamps each row with the source file name as the device
identifier."

Device names are normalised from filenames, e.g.
  fridge_*.csv          -> "fridge"
  garage_door_*.csv     -> "garage_door"
  motion_light_*.csv    -> "motion_light"
  weather_station_*.csv -> "weather_station"
  gps_tracker_*.csv     -> "gps_tracker"
  thermostat_*.csv      -> "thermostat"
  modbus_*.csv          -> "modbus"

If a directory contains a single already-merged CSV (no per-device
files), every row gets device="unknown_all" so the pipeline still runs;
device-aware stages then degrade to a single Gaussian (documented).
"""

import hashlib
import re
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd

# Canonical device names from the paper (Table 2)
KNOWN_DEVICES = [
    "fridge",
    "garage_door",
    "motion_light",
    "weather_station",
    "gps_tracker",
    "thermostat",
    "modbus",
]

_DEVICE_PATTERNS = [
    ("garage", "garage_door"),
    ("motion", "motion_light"),
    ("weather", "weather_station"),
    ("gps", "gps_tracker"),
    ("thermostat", "thermostat"),
    ("modbus", "modbus"),
    ("fridge", "fridge"),
]


def device_from_filename(path: Path) -> str:
    """Infer canonical device name from a CSV filename."""
    name = path.stem.lower()
    for token, device in _DEVICE_PATTERNS:
        if token in name:
            return device
    # Fallback: first alphabetic token of the filename
    m = re.search(r"[a-zA-Z]+", name)
    return m.group(0).lower() if m else "unknown"


def file_checksum(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def merge_device_csvs(
    input_dir: str,
    output_path: str,
    label_col: str = "type",
    nrows_per_file: Optional[int] = None,
) -> pd.DataFrame:
    """
    Concatenate all CSVs in `input_dir`, stamping `device` from filename.

    Returns the merged DataFrame and writes it to `output_path` (parquet).
    """
    in_dir = Path(input_dir)
    csvs = sorted(in_dir.glob("*.csv"))
    if not csvs:
        raise FileNotFoundError(f"No CSV files found in {in_dir}")

    frames: List[pd.DataFrame] = []
    manifest: List[Dict] = []

    for csv in csvs:
        device = device_from_filename(csv)
        df = pd.read_csv(csv, nrows=nrows_per_file)
        df["device"] = device
        df["source_file"] = csv.name
        frames.append(df)
        manifest.append(
            {
                "file": csv.name,
                "device": device,
                "rows": len(df),
                "columns": len(df.columns),
                "sha256": file_checksum(csv) if nrows_per_file is None else None,
            }
        )
        print(f"  {csv.name:<40} -> {device:<15} {len(df):>8,} rows")

    merged = pd.concat(frames, ignore_index=True)

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    merged.to_parquet(out, index=False)

    # Save manifest next to the parquet
    import json

    with open(out.with_suffix(".manifest.json"), "w") as f:
        json.dump({"files": manifest, "total_rows": len(merged)}, f, indent=2)

    print(f"Merged {len(csvs)} files -> {len(merged):,} rows -> {out}")
    return merged


def stamp_single_csv(csv_path: str, output_path: str, device: str = "unknown_all") -> pd.DataFrame:
    """
    Fallback for a single already-merged CSV: add a constant device column.
    Used until per-device TON_IoT files are provided.
    """
    df = pd.read_csv(csv_path)
    df["device"] = device
    df["source_file"] = Path(csv_path).name
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out, index=False)
    print(f"Stamped {len(df):,} rows with device='{device}' -> {out}")
    return df
