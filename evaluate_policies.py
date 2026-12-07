"""Compare policy outcomes recorded against the same call arrivals and shift window."""

import argparse
import csv
from dataclasses import dataclass
import json
import math
from pathlib import Path
from statistics import mean, quantiles


FIELDS = {
    "scenario_id", "call_id", "arrival_minute", "shift_end_minute", "outcome",
    "service_start_minute", "service_end_minute",
}


@dataclass(frozen=True)
class Call:
    arrival: float
    shift_end: float
    outcome: str
    start: float | None
    end: float | None


def read_ledger(path):
    calls = {}
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        if set(reader.fieldnames or []) != FIELDS:
            raise ValueError(f"{path.name}: expected columns {', '.join(sorted(FIELDS))}")
        for line, row in enumerate(reader, 2):
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"{path.name}, row {line}: wrong number of values.")
            key = (row["scenario_id"].strip(), row["call_id"].strip())
            if not all(key) or key in calls:
                raise ValueError(f"{path.name}, row {line}: missing or duplicate scenario and call ID")
            try:
                arrival = float(row["arrival_minute"])
                shift_end = float(row["shift_end_minute"])
                start = float(row["service_start_minute"]) if row["service_start_minute"] else None
                end = float(row["service_end_minute"]) if row["service_end_minute"] else None
            except (ValueError, TypeError) as error:
                raise ValueError(f"{path.name}, row {line}: invalid minute value") from error
            if any(not math.isfinite(v) or v < 0 for v in (arrival, shift_end, start, end) if v is not None):
                raise ValueError(f"{path.name}, row {line}: minute values must be finite and nonnegative")
            outcome = row["outcome"]
            if outcome == "served":
                if start is None or end is None or not arrival <= start <= end:
                    raise ValueError(f"{path.name}, row {line}: service must have arrival <= start <= end")
            elif outcome not in {"rejected", "queued"} or start is not None or end is not None:
                raise ValueError(f"{path.name}, row {line}: invalid outcome or service time on unserved call")
            calls[key] = Call(arrival, shift_end, outcome, start, end)
    if not calls:
        raise ValueError(f"{path.name}: no call outcomes")
    return calls


def workload(calls):
    return {key: (value.arrival, value.shift_end) for key, value in calls.items()}


def metrics(calls):
    served = [call for call in calls.values() if call.outcome == "served"]
    waits = [call.start - call.arrival for call in served]
    overtime = sum(max(0, call.end - max(call.start, call.shift_end)) for call in served)
    return {
        "offered_calls": len(calls),
        "served_calls": len(served),
        "rejected_calls": sum(call.outcome == "rejected" for call in calls.values()),
        "queued_at_horizon": sum(call.outcome == "queued" for call in calls.values()),
        "mean_served_wait_minutes": mean(waits) if waits else None,
        "p95_served_wait_minutes": (
            quantiles(waits, n=100, method="inclusive")[94] if len(waits) > 1 else (waits[0] if waits else None)
        ),
        "total_served_wait_minutes": sum(waits),
        "service_minutes_after_shift_end": overtime,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    try:
        baseline, candidate = (read_ledger(path) for path in (args.baseline, args.candidate))
        if workload(baseline) != workload(candidate):
            raise ValueError("Both ledgers must have identical scenario IDs, call IDs, arrivals and shift windows.")
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps({"baseline": metrics(baseline), "candidate": metrics(candidate)}, indent=2))


if __name__ == "__main__":
    main()
