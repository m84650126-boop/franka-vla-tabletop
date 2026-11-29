"""Export validated staging data using the LeRobot revision pinned by openpi.

Run with: uv run python -m tabletop.export_lerobot INPUT --repo-id user/dataset --root NEW_DIR
This command never uploads data and never replaces an existing output directory.
"""

import argparse
import json
from pathlib import Path

from tabletop.data import read_dataset, image_path


def export(source, repo_id, root, allow_synthetic=False):
    rows, manifest = read_dataset(source)
    if manifest["data_kind"] == "synthetic_fixture" and not allow_synthetic:
        raise ValueError("synthetic fixture is not training data; use --allow-synthetic for API testing only")
    if Path(root).exists():
        raise FileExistsError("output directory already exists; choose a new directory")
    # Delayed imports keep the offline validator free of GPU and LeRobot dependencies.
    import numpy as np
    from PIL import Image
    from lerobot.common.datasets.lerobot_dataset import LeRobotDataset

    source = Path(source)
    # Preflight every unique image before creating the dataset.
    dimensions = set()
    for name in {row[k] for row in rows for k in ("image", "wrist_image")}:
        with Image.open(image_path(source.parent, name)) as im:
            im.load()
            if im.mode != "RGB":
                raise ValueError(f"image must be RGB: {name}")
            dimensions.add(im.size)
    if len(dimensions) != 1:
        raise ValueError("all images must have the same resolution")
    width, height = dimensions.pop()
    dataset = LeRobotDataset.create(
        repo_id=repo_id, root=Path(root), robot_type="panda", fps=manifest["fps"],
        use_videos=False,
        features={
            "image": {"dtype": "image", "shape": (height, width, 3), "names": ["height", "width", "channel"]},
            "wrist_image": {"dtype": "image", "shape": (height, width, 3), "names": ["height", "width", "channel"]},
            "state": {"dtype": "float32", "shape": (8,), "names": ["state"]},
            "actions": {"dtype": "float32", "shape": (7,), "names": ["actions"]},
        },
        image_writer_threads=2,
    )
    current = None
    for row in rows:
        if current is not None and row["episode_id"] != current:
            dataset.save_episode()
        current = row["episode_id"]
        frame = {k: np.asarray(row[k], dtype=np.float32) for k in ("state", "actions")}
        for key in ("image", "wrist_image"):
            with Image.open(image_path(source.parent, row[key])) as im:
                frame[key] = np.asarray(im).copy()
        dataset.add_frame({**frame, "task": row["task"]})
    dataset.save_episode()
    (Path(root) / "staging_provenance.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("--repo-id", required=True)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--allow-synthetic", action="store_true")
    a = p.parse_args()
    export(a.source, a.repo_id, a.root, a.allow_synthetic)


if __name__ == "__main__":
    main()
