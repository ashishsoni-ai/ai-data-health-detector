from __future__ import annotations

import asyncio
import io
from datetime import datetime, timezone
from typing import Any
from functools import partial

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import LabelEncoder

from models.schemas import (
    AnomalyResult,
    ColumnProfile,
    PreAnalysis,
)

PLACEHOLDER_TOKENS = frozenset([
    "test", "todo", "tbd", "fix me", "fixme", "placeholder",
    "xxx", "???", "n/a", "na", "temp", "dummy", "sample",
    "null", "none", "-", "unknown", "tba", "pending",
])
DATE_KEYWORDS = frozenset(["date", "created", "updated", "modified", "timestamp", "due", "start", "end", "time", "at"])
ID_KEYWORDS   = frozenset(["id", "index", "row", "no", "#", "sr", "s.no", "uuid"])
STALE_DAYS    = 180
IF_CONTAMINATION = 0.05
IF_N_ESTIMATORS  = 200
LARGE_ROW_LIMIT  = 50_000


def _is_id_col(col: str) -> bool:
    return col.strip().lower() in ID_KEYWORDS


def _is_date_col(col: str) -> bool:
    return any(k in col.strip().lower() for k in DATE_KEYWORDS)


def _coerce_numeric(series: pd.Series) -> pd.Series:
    cleaned = series.astype(str).str.replace(r"[\$,€£%]", "", regex=True).str.strip()
    return pd.to_numeric(cleaned, errors="coerce")


def _profile_column(col: str, series: pd.Series) -> ColumnProfile:
    missing_mask = series.isna() | series.astype(str).str.strip().str.lower().isin(
        {"", "n/a", "null", "none", "-"}
    )
    missing_count = int(missing_mask.sum())
    missing_pct   = round(missing_count / max(len(series), 1) * 100, 2)

    numeric   = _coerce_numeric(series)
    is_numeric = numeric.notna().sum() > len(series) * 0.5

    sample = series.dropna().astype(str).str.strip().unique()[:5].tolist()

    profile = ColumnProfile(
        name=col, dtype=str(series.dtype),
        missing_count=missing_count, missing_pct=missing_pct,
        unique_count=int(series.nunique()), sample_values=sample,
        is_numeric=is_numeric,
    )
    if is_numeric and numeric.notna().any():
        profile.min  = round(float(numeric.min()),  4)
        profile.max  = round(float(numeric.max()),  4)
        profile.mean = round(float(numeric.mean()), 4)
        profile.std  = round(float(numeric.std()),  4)
    return profile


def _run_isolation_forest(df: pd.DataFrame) -> AnomalyResult:
    feature_cols: list[str] = []
    X_parts: list[pd.Series] = []

    for col in df.columns:
        if _is_id_col(col):
            continue
        numeric = _coerce_numeric(df[col])
        if numeric.notna().sum() > len(df) * 0.3:
            X_parts.append(numeric.fillna(numeric.median()).rename(col))
            feature_cols.append(col)
        else:
            s = df[col].astype(str).str.strip().str.lower()
            try:
                encoded = LabelEncoder().fit_transform(s)
                X_parts.append(pd.Series(encoded, name=col))
                feature_cols.append(col)
            except Exception:
                pass

    if not X_parts:
        return AnomalyResult()

    X = pd.concat(X_parts, axis=1).fillna(0).values
    fit_X = X
    if len(X) > LARGE_ROW_LIMIT:
        rng = np.random.default_rng(42)
        fit_X = X[rng.choice(len(X), LARGE_ROW_LIMIT, replace=False)]

    clf = IsolationForest(n_estimators=IF_N_ESTIMATORS, contamination=IF_CONTAMINATION, random_state=42, n_jobs=-1)
    clf.fit(fit_X)

    preds  = clf.predict(X)
    scores = clf.score_samples(X)
    anomaly_mask    = preds == -1
    anomaly_indices = np.where(anomaly_mask)[0]

    sorted_worst = anomaly_indices[np.argsort(scores[anomaly_indices])][:10]
    top_anomalies: list[dict[str, Any]] = []
    for idx in sorted_worst:
        row_data = {col: str(df.iloc[idx][col]) for col in feature_cols[:8]}
        row_data["_score"] = round(float(scores[idx]), 4)
        row_data["_row"]   = int(idx) + 2
        top_anomalies.append(row_data)

    return AnomalyResult(
        anomaly_rows   = [int(i) + 2 for i in anomaly_indices.tolist()],
        anomaly_scores = [round(float(s), 4) for s in scores[anomaly_mask].tolist()],
        contamination  = IF_CONTAMINATION,
        n_estimators   = IF_N_ESTIMATORS,
        features_used  = feature_cols,
        top_anomalies  = top_anomalies,
    )


def _pre_analyze_sync(df: pd.DataFrame) -> PreAnalysis:
    headers = df.columns.tolist()

    # Duplicates
    non_id = [c for c in headers if not _is_id_col(c)]
    dup_mask     = df.duplicated(subset=non_id, keep="first")
    duplicate_rows = (df.index[dup_mask] + 2).tolist()

    # Missing
    missing_by_column: dict[str, list[int]] = {}
    for col in headers:
        mask = df[col].isna() | df[col].astype(str).str.strip().str.lower().isin({"", "n/a", "null", "none", "-"})
        missing_by_column[col] = (df.index[mask] + 2).tolist()

    # Stale dates
    now = datetime.now(timezone.utc)
    stale_rows: list[dict[str, Any]] = []
    for col in headers:
        if not _is_date_col(col):
            continue
        parsed = pd.to_datetime(df[col], errors="coerce", utc=True)
        for i, dt in enumerate(parsed):
            if pd.isna(dt):
                continue
            age = (now - dt).days
            if age > STALE_DAYS:
                stale_rows.append({"row": i + 2, "column": col, "value": str(df.iloc[i][col]), "age_days": age})

    # Placeholders
    placeholder_rows: list[dict[str, Any]] = []
    for col in headers:
        for i, val in enumerate(df[col].astype(str)):
            if any(p in val.strip().lower() for p in PLACEHOLDER_TOKENS):
                placeholder_rows.append({"row": i + 2, "column": col, "value": val})

    column_profiles = [_profile_column(col, df[col]) for col in headers]
    anomaly = _run_isolation_forest(df)

    return PreAnalysis(
        duplicate_count   = len(duplicate_rows),
        duplicate_rows    = duplicate_rows,
        missing_by_column = missing_by_column,
        stale_count       = len(stale_rows),
        stale_rows        = stale_rows,
        placeholder_count = len(placeholder_rows),
        placeholder_rows  = placeholder_rows,
        column_profiles   = column_profiles,
        anomaly           = anomaly,
    )


async def pre_analyze(df: pd.DataFrame) -> PreAnalysis:
    """Offload CPU-bound ML work to thread pool so the event loop stays free."""
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, partial(_pre_analyze_sync, df))


def load_csv(content: bytes) -> pd.DataFrame:
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = content.decode("latin-1")

    df = pd.read_csv(
        io.StringIO(text),
        dtype=str,
        keep_default_na=False,
        skipinitialspace=True,
        on_bad_lines="skip",
    )
    df.columns = [c.strip() for c in df.columns]
    df = df.apply(lambda s: s.str.strip() if s.dtype == "object" else s)
    return df


def apply_auto_fixes(df: pd.DataFrame, pre: PreAnalysis) -> pd.DataFrame:
    fixed = df.copy()
    non_id = [c for c in fixed.columns if not _is_id_col(c)]
    fixed  = fixed.drop_duplicates(subset=non_id, keep="first").reset_index(drop=True)
    for col in fixed.columns:
        fixed[col] = fixed[col].apply(
            lambda v: "" if str(v).strip().lower() in PLACEHOLDER_TOKENS else v
        )
    return fixed
