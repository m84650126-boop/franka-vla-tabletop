import copy
import csv
import json
from pathlib import Path
import tempfile
import unittest

from tabletop.data import read_dataset
from tabletop.metrics import aggregate, wilson

ROOT = Path(__file__).resolve().parents[1]


class OfflineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        fixture = ROOT / "data/synthetic_demo"
        self.manifest = json.loads((fixture / "manifest.json").read_text(encoding="utf-8"))
        self.rows = [json.loads(s) for s in (fixture / "episodes.jsonl").read_text(encoding="utf-8").splitlines()]
        for name in {r[k] for r in self.rows for k in ("image", "wrist_image")}:
            p = self.root / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes((fixture / name).read_bytes())

    def write(self):
        (self.root / "manifest.json").write_text(json.dumps(self.manifest), encoding="utf-8")
        path = self.root / "episodes.jsonl"
        path.write_text("\n".join(json.dumps(r) for r in self.rows), encoding="utf-8")
        return path

    def test_valid_fixture(self):
        rows, _ = read_dataset(self.write())
        self.assertEqual(len(rows), 6)

    def test_reject_bad_vector_nonfinite_time_and_provenance(self):
        original = copy.deepcopy(self.rows)
        for field, value in [("state", [0]), ("actions", [float('nan')] * 7),
                             ("timestamp", -1), ("data_kind", "real_robot"), ("frame_index", True)]:
            with self.subTest(field=field):
                self.rows = copy.deepcopy(original)
                self.rows[0][field] = value
                with self.assertRaises(ValueError):
                    read_dataset(self.write())

    def test_reject_path_traversal(self):
        self.rows[0]["image"] = "../outside.png"
        with self.assertRaisesRegex(ValueError, "escapes"):
            read_dataset(self.write())

    def test_reject_missing_image(self):
        self.rows[0]["image"] = "missing.png"
        with self.assertRaisesRegex(ValueError, "missing"):
            read_dataset(self.write())

    def test_reject_repeated_episode(self):
        self.rows[-1]["episode_id"] = self.rows[0]["episode_id"]
        with self.assertRaisesRegex(ValueError, "contiguous"):
            read_dataset(self.write())

    def test_metrics_expected_values(self):
        result = aggregate(ROOT / "data/synthetic_demo/trials.csv")["groups"][0]
        self.assertEqual(result["trials"], 4)
        self.assertEqual(result["success_rate"], 0.5)
        self.assertEqual(result["mean_duration_success_s"], 12)
        self.assertAlmostEqual(result["success_wilson_95"][0], 0.150038989, places=7)

    def test_wilson_extremes(self):
        self.assertAlmostEqual(wilson(0, 10)[0], 0)
        self.assertAlmostEqual(wilson(10, 10)[1], 1)

    def test_metrics_reject_missing_duplicate_and_bad_time(self):
        with (ROOT / "data/synthetic_demo/trials.csv").open(encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            fields, original = reader.fieldnames, list(reader)
        for field, value in [("success", ""), ("duration_s", "nan"), ("trial_id", original[1]["trial_id"])]:
            with self.subTest(field=field):
                rows = copy.deepcopy(original)
                rows[0][field] = value
                path = self.root / "bad.csv"
                with path.open("w", encoding="utf-8", newline="") as f:
                    writer = csv.DictWriter(f, fieldnames=fields)
                    writer.writeheader()
                    writer.writerows(rows)
                with self.assertRaises(ValueError):
                    aggregate(path)


if __name__ == "__main__":
    unittest.main()
