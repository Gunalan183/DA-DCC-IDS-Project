"""
Dataset registry: inventory, checksums, and metadata for raw corpora.
"""

import json
from pathlib import Path
from typing import Dict, List

import pandas as pd


def inventory_directory(path: str) -> List[Dict]:
    """List CSV/parquet files with size and row estimates."""
    out = []
    for p in sorted(Path(path).rglob("*")):
        if p.suffix.lower() in (".csv", ".parquet"):
            out.append(
                {
                    "path": str(p),
                    "size_mb": round(p.stat().st_size / 1024 / 1024, 2),
                    "suffix": p.suffix,
                }
            )
    return out


def quick_profile(csv_path: str, nrows: int = 50000) -> Dict:
    """Lightweight profile used for registry metadata."""
    df = pd.read_csv(csv_path, nrows=nrows)
    return {
        "n_rows_sampled": len(df),
        "n_columns": len(df.columns),
        "columns": df.columns.tolist(),
        "dtypes": {c: str(t) for c, t in df.dtypes.items()},
        "missing_total": int(df.isnull().sum().sum()),
    }


def write_registry(path: str, entries: List[Dict]) -> Path:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w") as f:
        json.dump({"datasets": entries}, f, indent=2)
    return out
