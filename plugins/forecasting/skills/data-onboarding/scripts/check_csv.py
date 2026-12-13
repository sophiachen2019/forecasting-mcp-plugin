"""Check a metrics CSV against the Forecasting Agent Platform upload parser before uploading.

Mirrors backend/forecasting_platform/metric_store.py `replace_with_csv_text`:
long format when both the metric and value columns exist, otherwise wide format.
Reports how the parser will read the file, plus silent behaviours (dropped values,
columns that become covariates or metrics) and per-series readiness. Stdlib only.

Usage: python check_csv.py path/to/file.csv [--date-column date] [--metric-column metric_id]
       [--value-column value] [--segment-column segment_id] [--metric-columns a,b]
       [--holdout 4] [--horizon 8]
"""
import argparse
import csv
from collections import Counter, defaultdict
from datetime import date
import json
import math
import sys

DATE_FALLBACKS = {"date", "week", "ds", "timestamp"}
RESERVED = {"dimension", "dimension_id", "unit"}
FREQUENCY_BY_DAYS = {1: "daily", 7: "weekly", 28: "monthly", 29: "monthly", 30: "monthly",
                     31: "monthly", 90: "quarterly", 91: "quarterly", 92: "quarterly"}


def normalize_id(value):
    raw = str(value or "").strip().lower()
    cleaned = "".join(char if char.isalnum() else "_" for char in raw)
    return "_".join(part for part in cleaned.split("_") if part)


def parse_float(value):
    raw = str(value if value is not None else "").strip().replace(",", "")
    if not raw:
        return None
    try:
        parsed = float(raw)
    except ValueError:
        return None
    return parsed if math.isfinite(parsed) else None


def parse_date(value):
    return date.fromisoformat(str(value or "").strip()[:10])


def infer_frequency(dates):
    if len(dates) < 2:
        return None, []
    gaps = Counter((b - a).days for a, b in zip(dates, dates[1:]))
    step = gaps.most_common(1)[0][0]
    frequency = FREQUENCY_BY_DAYS.get(step)
    irregular = sorted(days for days in gaps if days != step and FREQUENCY_BY_DAYS.get(days) != frequency)
    return frequency or f"every {step} days", irregular


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path")
    parser.add_argument("--date-column", default="date")
    parser.add_argument("--metric-column", default="metric_id")
    parser.add_argument("--value-column", default="value")
    parser.add_argument("--segment-column", default="segment_id")
    parser.add_argument("--metric-columns", default="")
    parser.add_argument("--holdout", type=int, default=4)
    parser.add_argument("--horizon", type=int)
    args = parser.parse_args()

    errors, warnings = [], []
    with open(args.path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        headers = [header.strip() for header in (reader.fieldnames or [])]
        rows = [{(key or "").strip(): value for key, value in row.items()} for row in reader]
    if not headers:
        print(json.dumps({"ok": False, "errors": ["Empty file or missing header row"]}, indent=2))
        return 1

    date_column = args.date_column
    if date_column not in headers:
        date_column = next((h for h in headers if h.lower() in DATE_FALLBACKS), None)
        if not date_column:
            errors.append("No date column: name one 'date', 'week', 'ds' or 'timestamp', or pass --date-column")
    if not rows:
        errors.append("No data rows")
    if errors:
        print(json.dumps({"ok": False, "errors": errors}, indent=2))
        return 1

    is_long = args.metric_column in headers and args.value_column in headers
    segment_column = args.segment_column if args.segment_column in headers else None
    series = defaultdict(list)  # (metric_id, segment_id) -> [date]
    dropped = Counter()
    bad_dates = []
    covariate_columns, metric_columns = [], []

    if is_long:
        structural = {date_column, args.metric_column, args.value_column, args.segment_column} | RESERVED
        covariate_columns = [h for h in headers if h not in structural]
    else:
        ignored = {date_column, args.segment_column, "dimension", "dimension_id"}
        requested = [c.strip() for c in args.metric_columns.split(",") if c.strip()]
        missing = [c for c in requested if c not in headers]
        if missing:
            warnings.append(f"--metric-columns not in header and ignored: {missing}")
        metric_columns = [c for c in requested if c in headers and c not in ignored] or [h for h in headers if h not in ignored]
        covariate_columns = [h for h in headers if h not in ignored and h not in metric_columns]
        if not requested and len(metric_columns) > 1:
            warnings.append("Wide format without --metric-columns: every non-date column becomes its own metric. "
                            "If some columns are drivers (price, promo, holiday), pass --metric-columns so they become covariates.")

    for line, row in enumerate(rows, start=2):
        try:
            row_date = parse_date(row.get(date_column))
        except ValueError:
            bad_dates.append(line)
            continue
        segment = normalize_id(row.get(segment_column)) if segment_column else ""
        segment = segment or "all"
        if is_long:
            metric = normalize_id(row.get(args.metric_column))
            if not metric:
                dropped["blank metric_id"] += 1
                continue
            if parse_float(row.get(args.value_column)) is None:
                dropped[f"non-numeric value ({metric})"] += 1
                continue
            series[(metric, segment)].append(row_date)
        else:
            for column in metric_columns:
                if parse_float(row.get(column)) is None:
                    dropped[f"non-numeric value ({normalize_id(column)})"] += 1
                    continue
                series[(normalize_id(column), segment)].append(row_date)

    if bad_dates:
        errors.append(f"{len(bad_dates)} row(s) have a non-ISO date (expected YYYY-MM-DD); the server rejects the "
                      f"whole upload. First lines: {bad_dates[:5]}")
    for reason, count in dropped.items():
        warnings.append(f"{count} row value(s) silently skipped by the parser: {reason}")
    if covariate_columns:
        warnings.append(f"Numeric values in these columns become covariates: {[normalize_id(c) for c in covariate_columns]}")

    report_series = []
    for (metric, segment), dates in sorted(series.items()):
        duplicates = sum(count - 1 for count in Counter(dates).values() if count > 1)
        unique = sorted(set(dates))
        frequency, irregular = infer_frequency(unique)
        entry = {"metric_id": metric, "segment_id": segment, "points": len(unique),
                 "first": unique[0].isoformat(), "last": unique[-1].isoformat(), "frequency": frequency}
        if duplicates:
            entry["duplicate_dates"] = duplicates
        if irregular:
            entry["irregular_gaps_days"] = irregular[:10]
        # The backend clamps holdout to max(1, points - 5).
        entry["max_effective_holdout"] = max(1, len(unique) - 5)
        if args.holdout > entry["max_effective_holdout"]:
            entry["holdout_note"] = f"Requested holdout {args.holdout} will be reduced to {entry['max_effective_holdout']}"
        if args.horizon and args.horizon > len(unique):
            entry["horizon_note"] = f"Horizon {args.horizon} exceeds the {len(unique)} periods of history"
        report_series.append(entry)

    segments_per_metric = defaultdict(set)
    for metric, segment in series:
        segments_per_metric[metric].add(segment)
    result = {
        "ok": not errors and bool(series),
        "format": "long" if is_long else "wide",
        "date_column": date_column,
        "segment_column": segment_column,
        "rows": len(rows),
        "metrics": {metric: sorted(segments) for metric, segments in sorted(segments_per_metric.items())},
        "series": report_series,
        "errors": errors if series or errors else ["No parseable metric values"],
        "warnings": warnings,
    }
    print(json.dumps(result, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
