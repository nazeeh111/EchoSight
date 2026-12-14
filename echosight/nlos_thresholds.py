"""Compare first crossings on the published Figure 2 grid, without redoing the FFT."""

import csv
import hashlib
import json
import math
from pathlib import Path

from .fileio import parse_json_object, read_bytes_bounded, read_json_object

DIVISORS = (3, 4, 4.5, 5, 6)
DEFAULT = 4.5
SIDE = 55
SPACING = .001372
INDEXING = "zero-based native volume depth indices; source depth=(index+1)*spacing; null=no strict crossing"
ORIENTATION = "display rows/columns, both native spatial axes reversed"
PEAK_RULE = "first full-volume maximum; index0 for all-zero profiles is not a detection"
INTERPRETATION = "Threshold sensitivity only, not confidence, physical surface, uncertainty or resolution"
NATIVE_SOURCE = "full-precision full volume, before display quantization; same source axes and depth convention"
NAME = "threshold-diagnostics.json"
PUBLISHED = Path(__file__).parent / "notices/li2025" / NAME
PUBLISHED_SHA256 = "a5b32a4bc3b0dbf68db3869bd99742d51586d631121bd3b967661d43e640e3c0"
LIMIT = 1024 * 1024


def _grid(grid):
    if not (isinstance(grid, list) and len(grid) == SIDE and
            all(isinstance(row, list) and len(row) == SIDE for row in grid)):
        raise ValueError("Expected a 55 × 55 threshold grid")
    return [v for row in grid for v in row]


def _number(value):
    return type(value) in (float, int) and math.isfinite(value) and value >= 0


def compare_rules(diagnostic):
    """Use native crossings only. Missing rules never become zero-depth returns."""
    maximum = diagnostic.get("global_volume_maximum")
    grids = diagnostic.get("first_crossing_volume_indices")
    if (diagnostic.get("schema") != "echosight.nlos-threshold-diagnostics/1" or
            diagnostic.get("peak_rule") != PEAK_RULE or diagnostic.get("interpretation") != INTERPRETATION or
            diagnostic.get("volume_shape") != [3125, SIDE, SIDE] or
            diagnostic.get("index_convention") != INDEXING or diagnostic.get("grid_convention") != ORIENTATION or
            diagnostic.get("depth_bin_spacing_m") != SPACING or
            diagnostic.get("divisors") != list(DIVISORS) or diagnostic.get("default_divisor") != DEFAULT or
            not _number(maximum) or diagnostic.get("thresholds") != [maximum/d for d in DIVISORS] or
            not all(map(_number, diagnostic["thresholds"])) or
            not isinstance(grids, list) or len(grids) != len(DIVISORS)):
        raise ValueError("Expected Figure 2 native shape, depth spacing and five threshold rules")
    amplitudes = _grid(diagnostic.get("axial_maximum_amplitudes"))
    peaks = _grid(diagnostic.get("axial_maximum_volume_indices"))
    if not all(map(_number, amplitudes)) or max(amplitudes) != maximum:
        raise ValueError("Axial amplitudes disagree with the global maximum")
    columns = [_grid(grid) for grid in grids]
    counts = [sum(index is not None for index in column) for column in columns]
    distribution = [0] * (len(DIVISORS) + 1)
    pixels = []
    widest = None
    for i, crossings in enumerate(zip(*columns, strict=True)):
        peak = peaks[i]
        if type(peak) is not int or not 0 <= peak < 3125:
            raise ValueError("Invalid native peak index")
        detected = []
        for index, threshold in zip(crossings, diagnostic["thresholds"], strict=True):
            if (index is not None) != (amplitudes[i] > threshold):
                raise ValueError("Missing or unexpected strict crossing")
            if index is not None:
                if type(index) is not int or not 0 <= index <= peak or (detected and index > detected[-1]):
                    raise ValueError("Inconsistent crossing order or index")
                detected.append(index)
        row, col = divmod(i, SIDE)
        span = detected[0] - detected[-1] if len(detected) >= 2 else None
        distribution[len(detected)] += 1
        pixel = dict(display_rc=[row, col], native_rc=[SIDE-1-row, SIDE-1-col],
                     first_source_bins=[None if n is None else n+1 for n in crossings],
                     crossing_count=len(detected), span_bins=span)
        if span is not None and (widest is None or span > widest["span_bins"]):
            widest = pixel
        pixels.append(pixel)
    summary = dict(divisors=list(DIVISORS), default_divisor=DEFAULT, depth_bin_spacing_m=SPACING,
                   pixels_per_rule=counts, total_pixels=len(pixels), all_rules=distribution[-1],
                   some_rules=sum(distribution[1:-1]), no_rules=distribution[0], widest_span=widest,
                   interpretation="Sensitivity across detected first crossings only. Not uncertainty or physical accuracy.")
    return summary, pixels


def _check_fields(actual, expected, section, required=None):
    """Check all declared fixed metadata, including optional citation and axis labels."""
    if not isinstance(actual, dict):
        raise ValueError(f"Missing Figure 2 report section {section}")
    for key, value in expected.items():
        if required is not None and key not in required and key not in actual:
            continue
        if type(actual.get(key)) is not type(value) or actual[key] != value:
            raise ValueError(f"Figure 2 report and saved diagnostics do not agree on {section}.{key}")


def _read_run(folder):
    """Match fixed file names and hashes, without following paths supplied by a report."""
    from .nlos import fig2_contract

    if (folder / "FAILED.json").exists():
        raise ValueError("Run is marked failed or inconclusive")
    report = read_json_object(folder / "report.json", LIMIT)
    raw = read_bytes_bounded(folder / NAME, LIMIT)
    identity = dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
    contract = fig2_contract()
    for section, required in (
        ("source", {"sha256", "bytes", "variable", "shape", "dtype"}),
        ("method", {"sampling_hz", "K", "envelope", "spatial_interpolation", "threshold_divisor"}),
        ("coordinates", {"depth_bin_spacing_m", "registered_to_room_world", "independent_calibration"}),
    ):
        _check_fields(report.get(section), contract.pop(section), section, required)
    _check_fields(report, contract, "report", {"schema", "status", "preset"})
    _check_fields(report.get("files"), {NAME: identity}, "files")
    receipt = report.get("threshold_diagnostics")
    _check_fields(receipt, dict(file=NAME, **identity), "threshold_diagnostics")
    return raw, receipt, report.get("result")


def _check_result(receipt, result, diagnostic, pixels):
    rules = {key: diagnostic[key] for key in ("schema", "divisors", "default_divisor")}
    _check_fields(receipt, {**rules, "source": NATIVE_SOURCE, "interpretation": INTERPRETATION},
                  "threshold_diagnostics", rules)
    default = DIVISORS.index(DEFAULT)
    _check_fields(result, dict(volume_shape=diagnostic["volume_shape"],
                               threshold=diagnostic["thresholds"][default]), "result")
    bins = [p["first_source_bins"][default] for p in pixels if p["first_source_bins"][default] is not None]
    count = result.get("finite_depth_pixels")
    if type(count) is not int or count != len(bins):
        raise ValueError("Default crossing count differs from the saved result")
    for field, extreme in (("depth_min_m", min), ("depth_max_m", max)):
        value = result.get(field)
        # The worker multiplies bin, speed and sample period separately.
        # Allow only floating-point roundoff from applying the combined spacing.
        if bins:
            valid = _number(value) and math.isclose(value, extreme(bins) * SPACING, rel_tol=1e-15)
        else:
            valid = field in result and value is None
        if not valid:
            raise ValueError(f"Default crossings disagree with result.{field}")


def inspect_thresholds(folder, pixel, as_csv, output):
    if folder is None:
        raw = read_bytes_bounded(PUBLISHED, LIMIT)
        if hashlib.sha256(raw).hexdigest() != PUBLISHED_SHA256:
            raise ValueError("Published threshold diagnostic digest mismatch")
    else:
        raw, receipt, result = _read_run(folder)
    diagnostic = parse_json_object(raw)
    summary, pixels = compare_rules(diagnostic)
    if folder is not None:
        _check_result(receipt, result, diagnostic, pixels)
    digest = hashlib.sha256(raw).hexdigest()
    source = "published_saved_diagnostics" if folder is None else "local_report_diagnostics"
    if as_csv:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(["display_row", "display_column", "native_row", "native_column", "crossing_count",
                         "span_bins", *(f"first_bin_divisor_{d}" for d in DIVISORS),
                         "depth_bin_spacing_m", "source", "diagnostic_sha256", "interpretation"])
        for p in pixels:
            writer.writerow([*p["display_rc"], *p["native_rc"], p["crossing_count"], p["span_bins"],
                             *p["first_source_bins"], SPACING, source, digest, summary["interpretation"]])
        return
    summary.update(schema="echosight.nlos-threshold-comparison/1", diagnostic_sha256=digest,
                   source=source,
                   indexing="Zero-based row and column. One-based source bins. Null means unavailable.")
    if pixel is not None:
        row, col = pixel
        if not 0 <= row < SIDE or not 0 <= col < SIDE:
            raise ValueError("Expected a display row and column from 0 to 54")
        summary["pixel"] = pixels[row * SIDE + col]
    print(json.dumps(summary, indent=2, allow_nan=False), file=output)
