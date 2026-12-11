"""
Resource monitor (Phase 17): samples CPU/RAM of the current process and
host, and provides chunked prediction helpers so large frames never
materialise all leaf-embedding blocks at once.
"""

import os
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Iterator, List

import numpy as np
import pandas as pd

try:
    import psutil
    _HAS_PSUTIL = True
except ImportError:  # pragma: no cover
    _HAS_PSUTIL = False


@dataclass
class ResourceSnapshot:
    rss_mb: float
    vms_mb: float
    cpu_percent: float
    threads: int
    elapsed_s: float


@dataclass
class ResourceReport:
    samples: List[ResourceSnapshot] = field(default_factory=list)

    def peak_rss_mb(self) -> float:
        return max((s.rss_mb for s in self.samples), default=0.0)

    def mean_cpu(self) -> float:
        return float(np.mean([s.cpu_percent for s in self.samples])) if self.samples else 0.0

    def summary(self) -> dict:
        return {
            "n_samples": len(self.samples),
            "peak_rss_mb": self.peak_rss_mb(),
            "mean_cpu_percent": self.mean_cpu(),
            "elapsed_s": self.samples[-1].elapsed_s if self.samples else 0.0,
        }


@contextmanager
def monitor(interval_s: float = 0.5) -> Iterator[ResourceReport]:
    """Context manager that samples resources in a background thread."""
    report = ResourceReport()
    stop = {"flag": False}
    t0 = time.time()

    def sampler():
        proc = psutil.Process(os.getpid()) if _HAS_PSUTIL else None
        while not stop["flag"]:
            try:
                if proc is not None:
                    mi = proc.memory_info()
                    report.samples.append(ResourceSnapshot(
                        rss_mb=mi.rss / 1e6,
                        vms_mb=mi.vms / 1e6,
                        cpu_percent=proc.cpu_percent(interval=None),
                        threads=proc.num_threads(),
                        elapsed_s=time.time() - t0,
                    ))
                else:
                    report.samples.append(ResourceSnapshot(
                        rss_mb=0.0, vms_mb=0.0, cpu_percent=0.0,
                        threads=os.cpu_count() or 1, elapsed_s=time.time() - t0,
                    ))
            except Exception:
                pass
            time.sleep(interval_s)

    import threading
    th = threading.Thread(target=sampler, daemon=True)
    th.start()
    try:
        yield report
    finally:
        stop["flag"] = True
        th.join(timeout=2)


def chunked_predict(predict_fn, X: pd.DataFrame, chunk_size: int = 20000):
    """Apply predict_fn to X in row chunks; concatenate results."""
    parts = []
    for start in range(0, len(X), chunk_size):
        parts.append(predict_fn(X.iloc[start:start + chunk_size]))
    if parts and isinstance(parts[0], np.ndarray):
        return np.concatenate(parts, axis=0)
    if parts and isinstance(parts[0], pd.DataFrame):
        return pd.concat(parts, ignore_index=True)
    return parts
