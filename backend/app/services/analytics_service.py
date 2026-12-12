from decimal import Decimal
import numpy as np
import pandas as pd


def analyze_dataframe_and_build_chart(rows: list[dict], question: str = "") -> dict:
    if not rows:
        return {
            "row_count": 0,
            "columns": [],
            "summary_stats": {},
            "anomalies": [],
            "chart_config": {
                "type": "table",
                "title": "Query Results (No Rows Returned)",
                "x_key": "",
                "y_keys": [],
                "data": [],
            },
        }

    df = pd.DataFrame(rows)
    for c in df.columns:
        df[c] = df[c].apply(lambda v: float(v) if isinstance(v, Decimal) else v)
    columns = list(df.columns)
    numeric_cols = [c for c in columns if pd.api.types.is_numeric_dtype(df[c])]
    non_numeric_cols = [c for c in columns if c not in numeric_cols]

    # Try converting date-like string columns
    date_cols: list[str] = []
    for c in non_numeric_cols:
        if any(k in c.lower() for k in ("date", "day", "month", "week", "period", "time")):
            date_cols.append(c)

    summary_stats: dict = {}
    anomalies: list[dict] = []
    for col in numeric_cols:
        series = pd.to_numeric(df[col], errors="coerce").dropna()
        if len(series) == 0:
            continue
        mean_val = float(series.mean())
        std_val = float(series.std(ddof=0)) if len(series) > 1 else 0.0
        summary_stats[col] = {
            "sum": round(float(series.sum()), 2),
            "mean": round(mean_val, 2),
            "min": round(float(series.min()), 2),
            "max": round(float(series.max()), 2),
        }
        if std_val > 0 and len(series) >= 5:
            z_scores = (series - mean_val) / std_val
            for idx, z in z_scores.items():
                if abs(float(z)) >= 2.0:
                    label_col = date_cols[0] if date_cols else (non_numeric_cols[0] if non_numeric_cols else None)
                    anomalies.append(
                        {
                            "column": col,
                            "label": str(df.loc[idx, label_col]) if label_col else f"Row {idx}",
                            "value": round(float(series.loc[idx]), 2),
                            "z_score": round(float(z), 2),
                        }
                    )

    # Determine optimal Recharts visualization
    chart_type = "table"
    x_key = non_numeric_cols[0] if non_numeric_cols else columns[0]
    y_keys = numeric_cols[:3]
    q_lower = question.lower()

    if len(df) == 1 and len(numeric_cols) >= 1:
        chart_type = "kpi"
    elif date_cols and numeric_cols:
        x_key = date_cols[0]
        chart_type = "area" if ("trend" in q_lower or "over time" in q_lower or len(df) >= 7) else "line"
    elif non_numeric_cols and numeric_cols:
        if ("share" in q_lower or "breakdown" in q_lower or "distribution" in q_lower) and len(df) <= 7 and len(numeric_cols) == 1:
            chart_type = "pie"
        elif len(df) <= 25:
            chart_type = "bar"
        else:
            chart_type = "table"

    clean_data = df.head(50).where(pd.notnull(df.head(50)), None).to_dict(orient="records")

    return {
        "row_count": len(df),
        "columns": columns,
        "summary_stats": summary_stats,
        "anomalies": anomalies[:5],
        "chart_config": {
            "type": chart_type,
            "title": question[:80] if question else "Analytical Visualization",
            "x_key": x_key,
            "y_keys": y_keys,
            "data": clean_data,
        },
    }
