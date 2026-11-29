"""Validate a portable staging format before converting to pinned LeRobot v2."""

import json
import math
from pathlib import Path


def number(value, label):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{label}: expected a finite number")
    return value


def vector(value, size, label):
    if not isinstance(value, list) or len(value) != size:
        raise ValueError(f"{label}: expected {size} values")
    for item in value:
        number(item, label)


def image_path(root, relative):
    if not isinstance(relative, str) or not relative:
        raise ValueError("image path must be a nonempty relative path")
    path = (root / relative).resolve()
    if Path(relative).is_absolute() or not path.is_relative_to(root.resolve()):
        raise ValueError("image path escapes dataset directory")
    if not path.is_file():
        raise ValueError(f"image missing: {relative}")
    return path


def read_dataset(path):
    """Return validated records and manifest; reject mixed provenance and broken sequences.

    State is 8D [xyz, rotation-vector, two finger positions]. Action is 7D
    [controller-space delta xyz, delta rotation, gripper], in the declared convention.
    This is a staging format, NOT itself a LeRobot dataset.
    """
    path = Path(path)
    manifest = json.loads((path.parent / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("schema_version") != "tabletop-staging-v1":
        raise ValueError("unsupported staging schema")
    if manifest.get("data_kind") not in {"synthetic_fixture", "simulation", "real_robot"}:
        raise ValueError("manifest must declare data_kind")
    if manifest.get("action_convention") != "delta_ee_controller_6d_gripper":
        raise ValueError("unsupported action convention; map your controller explicitly")
    if manifest.get("state_convention") != "eef_xyz_rotvec_finger_positions":
        raise ValueError("unsupported state convention")
    if not str(manifest.get("units", "")).strip():
        raise ValueError("manifest must explain controller units and gripper sign")
    fps = number(manifest.get("fps"), "fps")
    if fps <= 0:
        raise ValueError("fps must be positive")
    rows, previous, closed, current = [], None, set(), None
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        label = f"line {line_no}"
        episode = row.get("episode_id")
        if not isinstance(episode, str) or not episode.strip():
            raise ValueError(f"{label}: episode_id must be nonempty")
        if episode != current:
            if current is not None:
                closed.add(current)
            if episode in closed:
                raise ValueError(f"{label}: episode must be contiguous")
            current, previous = episode, None
        idx = row.get("frame_index")
        if type(idx) is not int or idx != (0 if previous is None else previous["frame_index"] + 1):
            raise ValueError(f"{label}: frame_index must start at zero and increase by one")
        timestamp = number(row.get("timestamp"), "timestamp")
        if abs(timestamp - idx / fps) > 1e-4:
            raise ValueError(f"{label}: timestamp does not match declared fps")
        if not isinstance(row.get("task"), str) or not row["task"].strip():
            raise ValueError(f"{label}: task must be nonempty")
        if previous is not None and row["task"] != previous["task"]:
            raise ValueError(f"{label}: task changes inside episode")
        if row.get("data_kind") != manifest["data_kind"]:
            raise ValueError(f"{label}: mixed or undeclared data provenance")
        vector(row.get("state"), 8, f"{label} state")
        vector(row.get("actions"), 7, f"{label} actions")
        for key in ("image", "wrist_image"):
            image_path(path.parent, row.get(key))
        rows.append(row)
        previous = row
    if not rows:
        raise ValueError("dataset is empty")
    return rows, manifest


def summarize_dataset(path):
    rows, manifest = read_dataset(path)
    return {
        "data_kind": manifest["data_kind"],
        "episodes": len({row["episode_id"] for row in rows}),
        "frames": len(rows),
        "tasks": sorted({row["task"] for row in rows}),
        "fps": manifest["fps"],
        "image_check": "existence and path containment only; exporter checks RGB decoding",
    }
