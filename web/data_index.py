"""DATA TOAN browsing utilities.

The dataset is large (~228 MB across 4 batches × 7 categories). We expose:

* `categories()` — list of (batch, category, file_path, problem_count) tuples,
  derived by scanning the configured ``TCIH_DATA_ROOT``.
* `get_problem(batch, category, idx)` — read a single JSONL line by index.
* `iter_problems(batch, category, limit)` — stream problem summaries for the
  list view.

A line-offset index per file is cached in memory at process start so that
random access by index is O(1) after the first pass.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from threading import RLock
from typing import Dict, Iterable, List, Optional, Tuple

from django.conf import settings


@dataclass
class FileIndex:
    path: Path
    batch: str
    category: str
    offsets: List[int] = field(default_factory=list)  # byte offsets per line
    line_count: int = 0


_lock = RLock()
_files: Optional[List[FileIndex]] = None


# ---- discovery ------------------------------------------------------------


def _discover() -> List[FileIndex]:
    root: Path = settings.TCIH_DATA_ROOT
    out: List[FileIndex] = []
    if not root.exists():
        return out
    for batch_dir in sorted(p for p in root.iterdir() if p.is_dir()):
        batch_name = batch_dir.name
        for jsonl in sorted(batch_dir.glob("*.jsonl")):
            cat = jsonl.stem
            # strip trailing _N from category names like 'algebra_1'
            if "_" in cat and cat.split("_")[-1].isdigit():
                cat = "_".join(cat.split("_")[:-1])
            out.append(FileIndex(path=jsonl, batch=batch_name, category=cat))
    return out


def _ensure_indexed(fi: FileIndex) -> None:
    if fi.offsets:
        return
    offsets: List[int] = []
    with open(fi.path, "rb") as f:
        pos = 0
        for line in f:
            offsets.append(pos)
            pos += len(line)
    fi.offsets = offsets
    fi.line_count = len(offsets)


def _all_files() -> List[FileIndex]:
    global _files
    with _lock:
        if _files is None:
            _files = _discover()
        return _files


# ---- public API -----------------------------------------------------------


def categories() -> List[Dict]:
    """Returns one row per (batch, category, file)."""
    rows = []
    for fi in _all_files():
        _ensure_indexed(fi)
        cap = settings.TCIH_MAX_PROBLEMS_PER_FILE
        rows.append(
            {
                "batch": fi.batch,
                "category": fi.category,
                "filename": fi.path.name,
                "total": fi.line_count,
                "shown": min(fi.line_count, cap),
            }
        )
    return rows


def find(batch: str, category: str) -> Optional[FileIndex]:
    for fi in _all_files():
        if fi.batch == batch and fi.path.name.startswith(category):
            _ensure_indexed(fi)
            return fi
    return None


def iter_problems(batch: str, category: str, limit: int) -> List[Dict]:
    fi = find(batch, category)
    if fi is None:
        return []
    out: List[Dict] = []
    cap = min(limit, fi.line_count)
    with open(fi.path, "rb") as f:
        for i in range(cap):
            f.seek(fi.offsets[i])
            try:
                obj = json.loads(f.readline().decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                continue
            problem = obj.get("problem", "")
            out.append(
                {
                    "idx": i,
                    "preview": problem[:140] + ("…" if len(problem) > 140 else ""),
                    "answer": str(obj.get("answer", ""))[:80],
                    "step_count": len(obj.get("solution", [])),
                }
            )
    return out


def get_problem(batch: str, category: str, idx: int) -> Optional[Dict]:
    fi = find(batch, category)
    if fi is None or idx < 0 or idx >= fi.line_count:
        return None
    with open(fi.path, "rb") as f:
        f.seek(fi.offsets[idx])
        try:
            return json.loads(f.readline().decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return None
