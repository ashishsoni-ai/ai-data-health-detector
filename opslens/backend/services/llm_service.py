from __future__ import annotations
import json
from typing import Any
import httpx
from models.schemas import PreAnalysis

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
TIMEOUT  = 90.0


def _build_prompt(filename: str, row_count: int, headers: list[str], pre: PreAnalysis) -> str:
    missing_summary = {col: len(rows) for col, rows in pre.missing_by_column.items() if rows}
    anomaly_summary = {
        "total": len(pre.anomaly.anomaly_rows),
        "features": pre.anomaly.features_used,
        "top_rows": pre.anomaly.top_anomalies[:5],
    }
    col_profiles_short = [
        {
            "column": p.name, "dtype": p.dtype,
            "missing_pct": p.missing_pct, "unique": p.unique_count,
            "sample": p.sample_values[:3],
            **({"min": p.min, "max": p.max, "mean": p.mean, "std": p.std} if p.is_numeric else {}),
        }
        for p in pre.column_profiles
    ]

    return f"""You are OpsLens, a senior data-quality engineer AI.
Analyse the following pre-computed statistics for dataset "{filename}" and return a structured JSON audit report.

DATASET: {row_count} rows, {len(headers)} columns: {", ".join(headers)}

PRE-ANALYSIS (real computed numbers — trust these):
- Exact duplicate rows: {pre.duplicate_count} (rows: {pre.duplicate_rows[:10]})
- Missing values by column: {json.dumps(missing_summary)}
- Stale date entries (>{180}d): {pre.stale_count} (sample: {pre.stale_rows[:5]})
- Placeholder/junk values: {pre.placeholder_count} (sample: {pre.placeholder_rows[:5]})
- Isolation Forest anomalies: {json.dumps(anomaly_summary)}

COLUMN PROFILES:
{json.dumps(col_profiles_short, indent=2)}

Return ONLY valid JSON (no markdown, no preamble):
{{
  "summary": "2-3 sentence executive summary of data quality",
  "health_score": <integer 0-100>,
  "issues": [
    {{
      "id": "ISS-001",
      "type": "duplicate|missing_data|stale_data|anomaly|placeholder|schema_issue|inconsistency|outlier",
      "severity": "critical|high|medium|low",
      "title": "short title",
      "description": "precise description citing column names and counts",
      "affected_rows": <count>,
      "affected_columns": ["col"],
      "auto_fix": {{
        "action": "delete_duplicates|fill_median|fill_mode|fill_default|flag_for_review|normalize_values|remove_anomalies",
        "description": "what the fix does",
        "confidence": "high|medium|low",
        "example": "before -> after"
      }}
    }}
  ],
  "recommendations": [
    {{ "priority": 1, "title": "title", "detail": "specific detail", "impact": "expected outcome" }}
  ],
  "quick_wins": ["concrete action under 12 words", ...]
}}

Rules:
- health_score must reflect ALL severity; 0 = catastrophic, 100 = perfect
- One issue per distinct problem type
- Reference actual row numbers and column names from the data above
- 4-6 quick_wins, each under 12 words
"""


async def call_groq(api_key: str, filename: str, row_count: int, headers: list[str], pre: PreAnalysis) -> dict[str, Any]:
    if not api_key:
        raise ValueError("GROQ_API_KEY is not set in backend .env — see .env.example")

    prompt = _build_prompt(filename, row_count, headers, pre)

    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        resp = await client.post(
            GROQ_URL,
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
            json={
                "model": "llama-3.3-70b-versatile",
                "max_tokens": 4096,
                "temperature": 0.1,
                "messages": [{"role": "user", "content": prompt}],
            },
        )

    if resp.status_code != 200:
        try:
            err = resp.json()
            msg = err.get("error", {}).get("message", f"HTTP {resp.status_code}")
        except Exception:
            msg = f"HTTP {resp.status_code}"
        raise ValueError(f"Groq API error: {msg}")

    raw = resp.json()["choices"][0]["message"]["content"].strip()
    # Strip accidental markdown fences
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    try:
        return json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError(f"Groq returned invalid JSON: {e}. Raw (first 400 chars): {raw[:400]}")
