"""
OpsLens AI — /export endpoints.
Returns CSV downloads: cleaned data, flagged rows, anomaly rows.
"""

from __future__ import annotations

import io
from fastapi import APIRouter, HTTPException, Query, status
from fastapi.responses import StreamingResponse

from services.session_store import get_session
from services.ml_service import apply_auto_fixes

router = APIRouter()


def _csv_response(df, filename: str) -> StreamingResponse:
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/export/cleaned")
async def export_cleaned(session_id: str = Query(...)):
    """Remove duplicates + replace placeholder strings. Download as CSV."""
    sess = get_session(session_id)
    if not sess:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                            detail="Session expired or not found. Re-run analysis.")
    cleaned = apply_auto_fixes(sess["df"], sess["pre"])
    stem = sess["filename"].replace(".csv", "")
    return _csv_response(cleaned, f"{stem}_cleaned.csv")


@router.get("/export/flagged")
async def export_flagged(session_id: str = Query(...)):
    """Return only the rows with missing, placeholder, or stale values."""
    sess = get_session(session_id)
    if not sess:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                            detail="Session expired or not found. Re-run analysis.")

    df = sess["df"]
    pre = sess["pre"]

    # Collect all flagged 0-based row indices
    flagged_rows: set[int] = set()
    for rows in pre.missing_by_column.values():
        flagged_rows.update(r - 2 for r in rows)   # convert back to 0-based
    for entry in pre.placeholder_rows:
        flagged_rows.add(entry["row"] - 2)
    for entry in pre.stale_rows:
        flagged_rows.add(entry["row"] - 2)
    for r in pre.duplicate_rows:
        flagged_rows.add(r - 2)

    valid = [i for i in sorted(flagged_rows) if 0 <= i < len(df)]
    flagged_df = df.iloc[valid].copy()
    flagged_df.insert(0, "_flag_reason", "review")

    stem = sess["filename"].replace(".csv", "")
    return _csv_response(flagged_df, f"{stem}_flagged.csv")


@router.get("/export/anomalies")
async def export_anomalies(session_id: str = Query(...)):
    """Return only the rows identified as anomalies by Isolation Forest."""
    sess = get_session(session_id)
    if not sess:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                            detail="Session expired or not found. Re-run analysis.")

    df = sess["df"]
    pre = sess["pre"]

    # anomaly_rows are 1-based (includes header offset)
    zero_based = [r - 2 for r in pre.anomaly.anomaly_rows if 0 <= r - 2 < len(df)]
    anomaly_df = df.iloc[sorted(zero_based)].copy()

    # Attach anomaly scores where available
    score_map = dict(zip(
        [r - 2 for r in pre.anomaly.anomaly_rows],
        pre.anomaly.anomaly_scores,
    ))
    anomaly_df.insert(0, "_anomaly_score", [score_map.get(i, "") for i in sorted(zero_based)])

    stem = sess["filename"].replace(".csv", "")
    return _csv_response(anomaly_df, f"{stem}_anomalies.csv")
