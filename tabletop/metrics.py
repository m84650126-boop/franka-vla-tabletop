"""Aggregate trial logs with explicit denominators and Wilson confidence intervals."""

import csv
import math
from collections import defaultdict
from pathlib import Path

FLAGS = ("success", "localization_success", "grasp_success", "placement_success")
GROUP = ("data_kind", "suite", "model", "checkpoint")
REQUIRED = ("trial_id", "task", *GROUP, *FLAGS, "duration_s", "completed_steps", "total_steps")


def wilson(successes, count, z=1.959963984540054):
    if count <= 0:
        raise ValueError("count must be positive")
    p = successes / count
    scale = 1 + z * z / count
    center = (p + z * z / (2 * count)) / scale
    width = z * math.sqrt(p * (1 - p) / count + z * z / (4 * count * count)) / scale
    return [max(0.0, center - width), min(1.0, center + width)]


def aggregate(path):
    groups, ids = defaultdict(list), set()
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not set(REQUIRED).issubset(reader.fieldnames or []):
            raise ValueError(f"CSV requires columns: {', '.join(REQUIRED)}")
        for row in reader:
            for key in ("trial_id", "task", *GROUP):
                if not row.get(key, "").strip():
                    raise ValueError(f"missing {key}")
            if row["data_kind"] not in {"synthetic_fixture", "simulation", "real_robot"}:
                raise ValueError("invalid data_kind")
            if row["trial_id"] in ids:
                raise ValueError(f"duplicate trial_id: {row['trial_id']}")
            ids.add(row["trial_id"])
            for key in FLAGS:
                if row[key] not in {"0", "1"}:
                    raise ValueError(f"{key} must be 0 or 1; missing is not failure")
                row[key] = int(row[key])
            # Task-level success may differ from individual stage outcomes on long tasks.
            duration = float(row["duration_s"])
            if not math.isfinite(duration) or duration < 0:
                raise ValueError("duration_s must be finite and nonnegative")
            row["duration_s"] = duration
            done, total = int(row["completed_steps"]), int(row["total_steps"])
            if total <= 0 or not 0 <= done <= total:
                raise ValueError("require 0 <= completed_steps <= total_steps and total_steps > 0")
            row["completion"] = done / total
            groups[tuple(row[key] for key in GROUP)].append(row)
    if not groups:
        raise ValueError("no trials")
    result = []
    for key, trials in sorted(groups.items()):
        n = len(trials)
        success = sum(t["success"] for t in trials)
        successful = [t["duration_s"] for t in trials if t["success"]]
        result.append({
            **dict(zip(GROUP, key)), "trials": n,
            **{f"{flag}_rate": sum(t[flag] for t in trials) / n for flag in FLAGS},
            "success_wilson_95": wilson(success, n),
            "mean_duration_all_s": sum(t["duration_s"] for t in trials) / n,
            "mean_duration_success_s": sum(successful) / len(successful) if successful else None,
            "mean_task_completion": sum(t["completion"] for t in trials) / n,
        })
    return {"denominator": "all trials in each group; stage rates are unconditional", "groups": result}
