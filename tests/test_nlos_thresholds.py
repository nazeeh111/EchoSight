"""Checks against the public saved grids and explicitly synthetic controls."""

import contextlib
from copy import deepcopy
import csv
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from echosight import nlos, nlos_display
from echosight.cli import main
from echosight.nlos_thresholds import compare_rules, PUBLISHED, PUBLISHED_SHA256, SPACING


class ThresholdComparison(unittest.TestCase):
    def run_cli(self, *arguments, expected=0):
        output, errors = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            code = main(["nlos-thresholds", *map(str, arguments)])
        self.assertEqual(code, expected, errors.getvalue())
        if expected:
            self.assertEqual(output.getvalue(), "")
            self.assertNotIn("Traceback", errors.getvalue())
            return errors.getvalue()
        return output.getvalue()

    def test_published_grid_counts_widest_shift_and_coordinate_conventions(self):
        self.assertEqual(hashlib.sha256(PUBLISHED.read_bytes()).hexdigest(), PUBLISHED_SHA256)
        result = json.loads(self.run_cli("--pixel", 35, 39))
        self.assertEqual(result["source"], "published_saved_diagnostics")
        self.assertEqual(result["pixels_per_rule"], [431, 594, 645, 692, 757])
        self.assertEqual((result["all_rules"], result["some_rules"], result["no_rules"]), (431, 326, 2268))
        self.assertEqual(result["pixel"], result["widest_span"])
        self.assertEqual(result["pixel"]["native_rc"], [19, 15])
        self.assertEqual(result["pixel"]["first_source_bins"], [None, 907, 906, 890, 888])
        self.assertEqual(result["pixel"]["span_bins"], 19)
        self.assertIn("row and column", self.run_cli("--pixel", 55, 0, expected=2))
        self.assertIn("row and column", self.run_cli("--pixel", 0, -1, expected=2))

    def test_csv_agrees_cell_by_cell_with_all_saved_native_crossings(self):
        grids = json.loads(PUBLISHED.read_bytes())["first_crossing_volume_indices"]
        rows = list(csv.reader(io.StringIO(self.run_cli("--csv"))))
        self.assertEqual(len(rows), 3026)
        self.assertEqual(rows[0][-1], "interpretation")
        warning = json.loads(self.run_cli())["interpretation"]
        for ordinal, row in enumerate(rows[1:]):
            y, x = divmod(ordinal, 55)
            self.assertEqual(list(map(int, row[:4])), [y, x, 54-y, 54-x])
            values = [g[y][x] for g in grids]
            known = [v for v in values if v is not None]
            self.assertEqual(row[4], str(len(known)))
            self.assertEqual(row[5], str(max(known)-min(known)) if len(known) >= 2 else "")
            self.assertEqual(row[6:11], ["" if v is None else str(v+1) for v in values])
            self.assertEqual(row[-4:], [str(SPACING), "published_saved_diagnostics", PUBLISHED_SHA256, warning])

    def test_corrupt_or_inconsistent_grids_are_rejected(self):
        original = PUBLISHED.read_bytes()
        with tempfile.TemporaryDirectory() as folder:
            changed = Path(folder) / "changed.json"
            changed.write_bytes(original + b" ")
            with patch("echosight.nlos_thresholds.PUBLISHED", changed):
                self.assertIn("digest mismatch", self.run_cli(expected=2))
        for item in ("wrong_shape", "out_of_order", "false_crossing", "bool", "bad_threshold", "wrong_axes"):
            d = json.loads(original)
            grids = d["first_crossing_volume_indices"]
            if item == "wrong_shape":
                grids[0].pop()
            if item == "out_of_order":
                grids[1][35][39] = 1
            if item == "false_crossing":
                grids[0][35][39] = 1
            if item == "bool":
                grids[1][35][39] = True
            if item == "wrong_axes":
                d["grid_convention"] = "native axes"
            if item == "bad_threshold":
                d["thresholds"][0] = 0
            with self.subTest(item=item), self.assertRaises(ValueError):
                compare_rules(d)

    def test_zero_volume_has_no_depth_extrema(self):
        # A zero number is not the same measurement as an unknown depth.
        volume = np.zeros((3125, 55, 55))
        data = nlos_display.threshold_diagnostics(volume, SPACING)
        report = nlos.fig2_contract()
        report["result"] = dict(volume_shape=list(volume.shape), threshold=0.0, finite_depth_pixels=0,
                                depth_min_m=None, depth_max_m=None)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            raw = json.dumps(data).encode()
            (root / PUBLISHED.name).write_bytes(raw)
            identity = dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
            report["files"] = {PUBLISHED.name: identity}
            report["threshold_diagnostics"] = dict(file=PUBLISHED.name, schema=data["schema"], **identity,
                                                   divisors=data["divisors"], default_divisor=data["default_divisor"])
            (root / "report.json").write_text(json.dumps(report))
            result = json.loads(self.run_cli("--run", root))
            self.assertEqual(result["no_rules"], 3025)
            self.assertIsNone(result["widest_span"])
            report["result"]["depth_min_m"] = 0
            (root / "report.json").write_text(json.dumps(report))
            self.assertIn("depth_min_m", self.run_cli("--run", root, expected=2))
            del report["method"]["threshold_divisor"]
            (root / "report.json").write_text(json.dumps(report))
            self.assertIn("threshold_divisor", self.run_cli("--run", root, expected=2))

    def test_generated_full_grid_render_and_local_receipt(self):
        # Sparse synthetic volume. Index 0 must survive, equality with the
        # global threshold is not a crossing, and no return stays unknown.
        volume = np.zeros((3125, 55, 55))
        volume[0, 0, 0] = 4.5
        volume[7, 0, 1] = 1.
        volume[11, 0, 1] = 1.2
        depth = np.full((55, 55), np.nan)
        depth[0, 0], depth[0, 1] = SPACING, 12 * SPACING
        with tempfile.TemporaryDirectory() as folder, patch.object(nlos, "INPUT_SHA256", "synthetic-fixture"):
            root = Path(folder)
            report = nlos.fig2_contract()
            report.update(limits=["Synthetic only"], result=dict(
                finite_depth_pixels=2, depth_min_m=SPACING, depth_max_m=12 * SPACING,
                volume_shape=list(volume.shape), threshold=1.0))
            nlos_display.save_display(root, volume, depth, volume.max(axis=0), report)
            html = (root / 'inspection.html').read_text()
            self.assertIn('id="sensitivity"', html)
            self.assertIn('href="#pixel=54,53"', html)
            info = report["threshold_diagnostics"]
            report["files"] = {info["file"]: {"sha256": info["sha256"], "bytes": info["bytes"]}}
            (root / "report.json").write_text(json.dumps(report))
            result = json.loads(self.run_cli("--run", root, "--pixel", 54, 54))
            self.assertEqual(result["source"], "local_report_diagnostics")
            self.assertEqual(result["pixel"]["first_source_bins"], [1]*5)
            self.assertEqual(result["widest_span"]["first_source_bins"], [None, 12, 12, 8, 8])
            self.assertEqual(result["no_rules"], 3023)
            # These edits leave the sidecar bytes and the recorded hash intact.
            for section, key, value in (
                ("threshold_diagnostics", "schema", "unrelated/1"),
                ("threshold_diagnostics", "default_divisor", 3),
                ("threshold_diagnostics", "divisors", [2, 4.5]),
                ("threshold_diagnostics", "source", "display"),
                ("threshold_diagnostics", "interpretation", "calibrated"),
                ("source", "variable", "data_origin2"), ("source", "bytes", 1),
                ("source", "dtype", "float32"), ("source", "shape", [1, 1, 1]),
                ("source", "sha256", "wrong"), ("source", "archive_sha256", "wrong"),
                ("method", "threshold_divisor", 6), ("method", "sampling_hz", 500000),
                ("method", "K", 2), ("method", "spatial_interpolation", True),
                ("method", "envelope", 0), ("method", "code_zip_sha256", "wrong"),
                ("coordinates", "depth_bin_spacing_m", .1),
                ("coordinates", "independent_calibration", True),
                ("coordinates", "registered_to_room_world", True),
                ("coordinates", "volume_axes", ["z", "x", "y"]),
                ("result", "volume_shape", [1, 1, 1]), ("result", "threshold", 10.),
                ("result", "depth_min_m", 0), ("result", "depth_max_m", 11 * SPACING),
            ):
                with self.subTest(section=section, key=key):
                    changed = deepcopy(report)
                    changed[section][key] = value
                    (root / "report.json").write_text(json.dumps(changed))
                    error = self.run_cli("--run", root, "--csv", expected=2)
                    self.assertIn(f"{section}.{key}", error)
            report["result"]["finite_depth_pixels"] = 1
            (root / "report.json").write_text(json.dumps(report))
            self.assertIn("count differs", self.run_cli("--run", root, expected=2))
            (root / info["file"]).write_bytes(b"{}")
            self.assertIn("do not agree", self.run_cli("--run", root, expected=2))
            (root / "FAILED.json").write_text("{}")
            self.assertIn("failed", self.run_cli("--run", root, expected=2))
