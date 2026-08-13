"""
CICIDS2017 loader — raw CSVs → a single clean, numeric, deduplicated array.

Why this module is chunked, per-file and memmap-based
-----------------------------------------------------
The full dataset is 2,830,743 flows x 78 features. As float64 that is 1.8 GB
before any copy is made; a naive ``pd.concat`` of eight DataFrames peaks well
over 4 GB and dies on a normal laptop. We therefore:

  1. clean each CSV independently and cache it as a float32 ``.npy`` part,
  2. store a 64-bit hash per surviving row alongside it,
  3. merge the parts into one memmap, dropping globally duplicated rows.

Peak RAM stays at roughly one file (~150 MB). Stage 1 is idempotent and
cached per file, so an interrupted run resumes instead of restarting.

Cleaning steps applied (all documented in data/README.md)
---------------------------------------------------------
  * column names stripped of whitespace              (' Label' -> 'Label')
  * CP1252 decoding so the web-attack en-dash survives
  * identifier columns dropped if present (no leakage from IP / timestamp)
  * non-numeric cells coerced to NaN
  * +/-inf -> NaN   (Flow Bytes/s, Flow Packets/s divide by a zero duration)
  * rows containing NaN dropped, with a per-class audit of what was lost
  * exact duplicate rows (features + label) dropped GLOBALLY across files
  * labels normalised and encoded to int8 class ids

Usage
-----
    python -m src.data.loader --audit          # class distribution only
    python -m src.data.loader --stage1         # clean + cache all parts
    python -m src.data.loader --stage1 --only 0 2   # just files 0 and 2
    python -m src.data.loader --stage2         # merge + global dedupe
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

from src.utils.config import (
    CICIDS_FILES,
    CLASS_NAMES,
    CSV_ENCODING,
    DATASET_META,
    FEATURES_JSON,
    LABEL_ALIASES,
    PROC_DIR,
    RAW_DIR,
    X_CLEAN,
    Y_CLEAN,
)
from src.utils.logger import Timer, get_logger

log = get_logger(__name__)

CHUNK_ROWS = 200_000
PARTS_DIR = PROC_DIR / "parts"
PARTS_DIR.mkdir(parents=True, exist_ok=True)

# Columns that must never reach the model: they identify the flow rather than
# describe its behaviour, and would let the model memorise the attack schedule
# instead of learning traffic patterns. Absent from the MachineLearningCSV
# distribution, but dropped defensively in case a different export is used.
IDENTIFIER_COLS = {
    "Flow ID", "Source IP", "Src IP", "Destination IP", "Dst IP",
    "Source Port", "Src Port", "Timestamp", "SimillarHTTP", "Unnamed: 0",
}

_CLASS_TO_ID = {name: i for i, name in enumerate(CLASS_NAMES)}
_ALNUM_RE = re.compile(r"[^a-z0-9]")


# ── label handling ──────────────────────────────────────────────────────────
def normalise_label(raw: str) -> str:
    """Map a raw CICIDS2017 label string to a canonical class name.

    Handles the CP1252 en-dash (byte 0x96) in the three web-attack labels
    and any stray whitespace.

    Args:
        raw: Label exactly as it appears in the CSV.

    Returns:
        One of ``config.CLASS_NAMES``.

    Raises:
        KeyError: If the label is unrecognised — failing loudly is safer than
            silently creating a 16th class.
    """
    s = str(raw).strip()
    if s.lower() in LABEL_ALIASES:
        return LABEL_ALIASES[s.lower()]
    # The published CSVs already contain a mangled separator in the three
    # web-attack labels: the bytes are EF BF BD (UTF-8 for U+FFFD), i.e. the
    # dataset authors' own export lost the original en-dash. No encoding
    # choice recovers it, so we compare on alphanumerics only.
    compact = _ALNUM_RE.sub("", s.lower())
    for canon in CLASS_NAMES:
        if compact == _ALNUM_RE.sub("", canon.lower()):
            return canon
    raise KeyError(f"Unrecognised label: {raw!r}")


def _feature_columns(df: pd.DataFrame) -> list[str]:
    """Ordered list of usable feature columns (everything but Label/IDs)."""
    return [c for c in df.columns
            if c != "Label" and c not in IDENTIFIER_COLS]


# ── stage 1: per-file cleaning ──────────────────────────────────────────────
def clean_file(file_idx: int, force: bool = False) -> dict:
    """Clean one CICIDS2017 CSV and cache it as float32 .npy parts.

    Args:
        file_idx: Index into ``config.CICIDS_FILES``.
        force: Re-clean even if the cached part exists.

    Returns:
        Per-file statistics dict (also written next to the part as JSON).
    """
    fname = CICIDS_FILES[file_idx]
    stem = PARTS_DIR / f"part{file_idx:02d}"
    meta_path = Path(f"{stem}_meta.json")
    if meta_path.exists() and not force:
        log.info("part%02d already cached (%s) — skipping", file_idx, fname)
        return json.loads(meta_path.read_text())

    path = RAW_DIR / fname
    if not path.exists():
        raise FileNotFoundError(f"Missing dataset file: {path}")

    feature_names: list[str] | None = None
    xs: list[np.ndarray] = []
    ys: list[np.ndarray] = []
    hs: list[np.ndarray] = []
    raw_counts: Counter[str] = Counter()
    kept_counts: Counter[str] = Counter()
    n_raw = n_bad = n_null = 0

    with Timer(f"cleaning {fname}", log):
        for chunk in pd.read_csv(path, encoding=CSV_ENCODING,
                                 chunksize=CHUNK_ROWS, low_memory=False):
            chunk.columns = [c.strip() for c in chunk.columns]
            n_raw += len(chunk)

            # A handful of rows in the Thursday-Infiltration export have a
            # null label (trailing/blank records). An unlabelled flow cannot
            # be used for supervised learning and cannot be scored, so it is
            # dropped and counted rather than guessed at.
            null_lab = chunk["Label"].isna()
            if null_lab.any():
                n_null += int(null_lab.sum())
                chunk = chunk[~null_lab]
                if chunk.empty:
                    continue

            labels = chunk["Label"].map(normalise_label)
            raw_counts.update(labels.value_counts().to_dict())

            if feature_names is None:
                feature_names = _feature_columns(chunk)

            feats = chunk[feature_names].apply(pd.to_numeric, errors="coerce")
            feats = feats.replace([np.inf, -np.inf], np.nan)

            valid = feats.notna().all(axis=1)
            n_bad += int((~valid).sum())
            feats, labels = feats[valid], labels[valid]
            if feats.empty:
                continue
            feats = feats.astype(np.float32)

            # 64-bit row hash over features + label, used for global
            # duplicate detection in stage 2 without ever holding the whole
            # matrix in memory.
            h = pd.util.hash_pandas_object(
                feats.assign(_lbl=labels.values), index=False
            ).to_numpy(dtype=np.uint64)

            xs.append(feats.to_numpy(np.float32, copy=False))
            ys.append(np.fromiter((_CLASS_TO_ID[s] for s in labels),
                                  np.int8, len(labels)))
            hs.append(h)
            kept_counts.update(Counter(labels))

    X = np.vstack(xs) if xs else np.empty((0, len(feature_names or [])), np.float32)
    y = np.concatenate(ys) if ys else np.empty(0, np.int8)
    h = np.concatenate(hs) if hs else np.empty(0, np.uint64)

    np.save(f"{stem}_X.npy", X)
    np.save(f"{stem}_y.npy", y)
    np.save(f"{stem}_h.npy", h)
    if feature_names and not FEATURES_JSON.exists():
        FEATURES_JSON.write_text(json.dumps(feature_names, indent=2))

    stats = {
        "file": fname,
        "n_raw": n_raw,
        "n_kept": int(len(y)),
        "n_dropped_nan_inf": n_bad,
        "n_dropped_null_label": n_null,
        "class_counts_raw": {k: int(v) for k, v in raw_counts.items()},
        "class_counts_kept": {k: int(v) for k, v in kept_counts.items()},
    }
    meta_path.write_text(json.dumps(stats, indent=2))
    log.info("part%02d: %s raw → %s kept (%s dropped for NaN/inf)",
             file_idx, f"{n_raw:,}", f"{len(y):,}", f"{n_bad:,}")
    return stats


# ── stage 2: merge + global dedupe ──────────────────────────────────────────
def merge_parts(force: bool = False) -> dict:
    """Merge cached parts into one memmap, dropping global duplicates.

    Duplicate policy: the first occurrence of a (features, label) row is
    kept, every later occurrence is dropped. Deduplicating *before* the
    train/test split is essential — an identical flow appearing in both
    splits is leakage and inflates test scores.

    Returns:
        The metadata dict written to ``dataset_meta.json``.
    """
    if X_CLEAN.exists() and not force:
        log.info("Clean dataset already built — skipping merge.")
        return json.loads(DATASET_META.read_text())

    metas = [json.loads((PARTS_DIR / f"part{i:02d}_meta.json").read_text())
             for i in range(len(CICIDS_FILES))]

    hashes = [np.load(PARTS_DIR / f"part{i:02d}_h.npy")
              for i in range(len(CICIDS_FILES))]
    all_h = np.concatenate(hashes)
    _, first_idx = np.unique(all_h, return_index=True)
    keep_mask = np.zeros(len(all_h), bool)
    keep_mask[first_idx] = True
    n_dupe = int((~keep_mask).sum())
    log.info("Global dedupe: %s rows → %s unique (%s duplicates dropped)",
             f"{len(all_h):,}", f"{keep_mask.sum():,}", f"{n_dupe:,}")

    n_total = int(keep_mask.sum())
    n_feat = np.load(PARTS_DIR / "part00_X.npy", mmap_mode="r").shape[1]

    out = np.lib.format.open_memmap(X_CLEAN, mode="w+", dtype=np.float32,
                                    shape=(n_total, n_feat))
    y_out = np.empty(n_total, np.int8)

    kept_counts: Counter[str] = Counter()
    pos = 0          # write cursor in the output
    off = 0          # read cursor in the concatenated hash space
    for i in range(len(CICIDS_FILES)):
        Xp = np.load(PARTS_DIR / f"part{i:02d}_X.npy", mmap_mode="r")
        yp = np.load(PARTS_DIR / f"part{i:02d}_y.npy")
        m = keep_mask[off:off + len(yp)]
        off += len(yp)
        k = int(m.sum())
        if k:
            out[pos:pos + k] = Xp[m]
            y_out[pos:pos + k] = yp[m]
            pos += k
        for cid, cnt in zip(*np.unique(yp[m], return_counts=True)):
            kept_counts[CLASS_NAMES[cid]] += int(cnt)
        del Xp
    out.flush()
    del out

    np.save(Y_CLEAN, y_out)

    meta = {
        "n_rows_raw": sum(m["n_raw"] for m in metas),
        "n_rows_after_nan_drop": sum(m["n_kept"] for m in metas),
        "n_rows_clean": n_total,
        "n_features": int(n_feat),
        "n_rows_dropped_nan_inf": sum(m["n_dropped_nan_inf"] for m in metas),
        "n_rows_dropped_duplicate": n_dupe,
        "class_counts_raw": dict(Counter(
            {k: v for m in metas for k, v in m["class_counts_raw"].items()}
        )),
        "class_counts_clean": dict(kept_counts),
        "class_names": list(CLASS_NAMES),
        "per_file": metas,
    }
    # class_counts_raw needs summing, not overwriting
    raw_total: Counter[str] = Counter()
    for m in metas:
        raw_total.update(m["class_counts_raw"])
    meta["class_counts_raw"] = dict(raw_total)

    DATASET_META.write_text(json.dumps(meta, indent=2))
    log.info("Clean dataset: %s rows x %d features", f"{n_total:,}", n_feat)
    return meta


def load_clean() -> tuple[np.ndarray, np.ndarray, list[str]]:
    """Load the clean dataset.

    Returns:
        ``(X, y, feature_names)`` where X is a read-only float32 memmap.
    """
    X = np.load(X_CLEAN, mmap_mode="r")
    y = np.load(Y_CLEAN)
    names = json.loads(FEATURES_JSON.read_text())
    return X, y, names


def audit() -> None:
    """Print the raw class distribution without building anything."""
    total = 0
    counts: Counter[str] = Counter()
    for fname in CICIDS_FILES:
        df = pd.read_csv(RAW_DIR / fname, encoding=CSV_ENCODING,
                         usecols=lambda c: c.strip() == "Label",
                         low_memory=False)
        df.columns = [c.strip() for c in df.columns]
        counts.update(df["Label"].map(normalise_label)
                      .value_counts().to_dict())
        total += len(df)
        log.info("%-58s %9s rows", fname, f"{len(df):,}")
    log.info("TOTAL %s flows", f"{total:,}")
    for name, c in counts.most_common():
        log.info("  %-28s %9s  (%6.3f%%)  imbalance 1:%s",
                 name, f"{c:,}", 100 * c / total,
                 f"{counts['BENIGN'] // max(c, 1):,}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Build the CICIDS2017 dataset")
    ap.add_argument("--audit", action="store_true")
    ap.add_argument("--stage1", action="store_true", help="clean + cache")
    ap.add_argument("--stage2", action="store_true", help="merge + dedupe")
    ap.add_argument("--only", type=int, nargs="*", help="file indices")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    if args.audit:
        audit()
    if args.stage1:
        for i in (args.only if args.only else range(len(CICIDS_FILES))):
            clean_file(i, force=args.force)
    if args.stage2:
        merge_parts(force=args.force)
