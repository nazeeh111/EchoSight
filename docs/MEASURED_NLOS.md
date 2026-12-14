# Measured non-line-of-sight ultrasound

`echosight nlos-fig2` reconstructs a published measured scene containing an H,
a dinosaur and a resolution star from reflected ultrasound. PHANTOM is this
measured-imaging direction inside EchoSight. It shares the package and CLI;
the supplied room demo model is a separate simulation.

## Compare the five thresholds

After the [source installation](../README.md#install-the-backend), use
`echosight nlos-thresholds` to summarize the saved diagnostic grids or
`echosight nlos-thresholds --pixel 35 39` to include an individual position.
No raw input, FFT, device or internet connection is needed. For tabular
analysis, `echosight nlos-thresholds --csv` writes one row per display
pixel to standard output with source type, bin spacing, diagnostic digest
and an interpretation limit on every row.

The bundled file is the exact [published diagnostic data](https://github.com/nazeeh111/EchoSight/blob/02973b002af047e7a6fc74f355021ae54826471a/threshold-diagnostics.json)
derived from Li et al.’s [Figure 2 measurement](https://researchdata.gla.ac.uk/2046/).
SHA-256 is `a5b32a4bc3b0dbf68db3869bd99742d51586d631121bd3b967661d43e640e3c0`.
It contains first crossings and axial maxima. The raw measurements and the
full reconstructed volume remain external.

| Maximum divided by | Detected pixels | Unknown pixels |
| ---: | ---: | ---: |
| 3 | 431 | 2594 |
| 4 | 594 | 2431 |
| 4.5 (default) | 645 | 2380 |
| 5 | 692 | 2333 |
| 6 | 757 | 2268 |

Each number uses the **first strict crossing**, computed before display
quantization on the full volume. A higher divisor lowers the threshold.
`span_bins` is the difference between latest and earliest detected first
crossings. Fewer than two detections yields null. Equal crossings yield
zero. Missing values are empty in CSV and null in JSON. Ties for the widest
span use the first display position in row-major order.

Display and native array coordinates start at zero, with both lateral axes
reversed. Display (35, 39) refers to native (19, 15). Source bins count from
one. [Inspect this pixel](https://nazeeh111.github.io/EchoSight/#pixel=35,39)
to see the 19-bin span under four detected rules. This is threshold
sensitivity in unregistered source coordinates. The five rules are neither
independent observations nor confidence intervals.

To examine a completed local reconstruction, add `--run work/fig2`. The
command reads only `report.json` and `threshold-diagnostics.json` from that
directory. It checks the pinned input identity, source array, processing
settings, coordinate declarations, sidecar hash, threshold rules and volume
shape. The default crossings must reproduce the reported threshold,
detection count and depth range. Runs marked failed are rejected. These
checks establish consistency between the supplied files. They cannot
authenticate their origin or independently verify the source volume. Preserve the full
output for independent recomputation.

## Exact input and execution

[Install the backend](../README.md#install-the-backend): Python 3.12,
NumPy 2.3.5 and SciPy 1.18.1 on local macOS/Linux. No additional packages are
needed. The command admits one exact case. Before running, budget **6 GiB** of
working memory and at least **1 GiB** free at both temporary/output locations.
This is an estimate, not a hard memory limit or a measurement of free RAM.

Obtain [official Fig2.zip](https://researchdata.gla.ac.uk/2046/3/Fig2.zip)
from the [Glasgow record](https://researchdata.gla.ac.uk/2046/). There is no
automatic download. The archive is 234,048,284 bytes, SHA-256:

```text
ad6f7a44562e4fc74b4a61cd15223ce9f49338f879a16142bf4bb25782c656fd
```

Extract its sole member, `2024_2_29_22_26_32641_star_dig_H.mat`, into your data
folder. The MAT file is 239,719,404 bytes, SHA-256:

```text
bddb46d4c26457b8364bb63c646c6d558c4db0d3004f36de0bd87d34f2a702f4
```

The selected input is `data_origin`: **55 × 55 × 25,000 float64 values**, sampled
at the source's declared **1 MHz**. The second `data_origin2` array is not
selected. Dataset and code use CC BY 4.0.

```sh
mkdir -p work
# Verify the exact input and see resources; this creates no output directory.
echosight nlos-fig2 --input /your/data/2024_2_29_22_26_32641_star_dig_H.mat \
  --output work/fig2 --preset li2025-fig2-phase-native \
  --sample-rate-hz 1000000 --estimate-only

# Execute into a new directory.
echosight nlos-fig2 --input /your/data/2024_2_29_22_26_32641_star_dig_H.mat \
  --output work/fig2 --preset li2025-fig2-phase-native \
  --sample-rate-hz 1000000
```

`python -m echosight` is equivalent. The input is copied into a private temporary
snapshot and its exact size/hash verified before MATLAB decoding. The fixed
worker receives that snapshot, not a path from a project or JSON file. Symlinks,
wrong bytes, unsupported presets/rates, insufficient declared budgets and
existing outputs refuse. The output parent must already exist.

No output is overwritten. A failed or interrupted run retains partial files and
`FAILED.json`; choose a fresh directory for another attempt. The worker uses
one FFT thread, 240-second soft/250-second hard POSIX CPU limits, and a 300-second
parent wall deadline.

## Inspect and reuse the result

Open generated `inspection.html` in a browser. Its native **55 × 55**
depth-colored image, linear amplitude image and interactive axial slice view
use actual saved output. Scrub consecutive source depth bins from about
**1.0 to 1.7 m**, step a bin at a time, or enter a source bin directly. Select a
pixel by touch, keyboard arrows or its display row and column. The 2× crop
enlarges a 27 × 27 block of existing pixels and updates the plotted axis bounds.
Eight-bit slice displays add no voxels. `volume.npy` preserves full precision. Source y increases downward in
this display. These coordinates are not registered into the room/world frame.

`report.json` records input/source hashes, method, preset, axes, threshold,
resources, limits and every saved artifact hash. Its schema,
`echosight.nlos-fig2-report/1`, is separate from room-result schemas.

| Array | Values |
| --- | --- |
| `volume.npy` | 3,125 × 55 × 55 float64 reconstructed amplitudes |
| `depth_m.npy` | 55 × 55 float64 first strict global-threshold crossings, counted from 1; NaN means unknown, not zero distance |
| `maximum_amplitude.npy` | 55 × 55 float64 axial maxima |

Load with `numpy.load(path, allow_pickle=False)`. Use `mmap_mode='r'` to avoid
loading the entire 75.6 MB volume at once. `preflight.json`, `run.json` and
`worker.log` retain execution evidence. `axial-display.bin` is a bounded,
quantized display subset; its native indices, scaling and hash are in the report.

The hosted explorer uses the same renderer as `inspection.html`. The two saved
projections, source notes and links also work with JavaScript disabled. To regenerate the public explorer locally from the pinned public snapshot,
run these commands in a full source checkout with the Pages history. Both
output folders must be new.

```sh
mkdir -p work
mkdir work/original-fig2 work/inspection
git archive 6a99be15b81fb990f3a41ec3dd236cdcdf663778 index.html threshold-diagnostics.json NOTICE.md | tar -x -C work/original-fig2
cp work/original-fig2/NOTICE.md work/original-fig2/threshold-diagnostics.json work/inspection/
python -m tools.reframe_published_inspection work/original-fig2 work/inspection/index.html
```

This reuses the saved projections, quantized slices and full-precision
crossing decisions. The comparison summarizes those decisions without
recomputing any amplitudes or crossings.

## Method, evidence and limits

This adapts Li et al.'s [released code](../echosight/LICENSE_SCOPE.txt)
for [DOI 10.1038/s42005-025-02335-3](https://doi.org/10.1038/s42005-025-02335-3).
It retains phase and uses three adjacent pairwise sums (K = 3), no envelope,
no spatial upsampling, a padded FFT, linear Stolt migration, an inverse FFT,
and a `max(volume) / 4.5` threshold. Slabbed interpolation changes allocations,
not the method. The packaged notice includes source identities and changes;
it does not relicense pre-existing EchoSight files.

An independent review checked a small direct-DFT/scalar-interpolation reference
and source identities. Its largest small-volume error was 1.01e-16, with equal
depths. One actual local dataset run took 14.65 seconds with 3.10 GiB peak worker
memory. That is one baseline-port observation on one Mac, not a cross-platform
benchmark. The example qualitatively resembles published Figure 2c; native
MATLAB output and a quantitative physical-accuracy reference were unavailable.
Each integrated command records its own resource use.

Paper Methods describes a ±30 kHz band-pass absent from the released Figure 2
scripts; input prefilter status is unknown. Absolute depth calibration, carrier
frequency, time-zero offset, sound-speed calibration and room transform remain
unresolved. Published depth labels differ from this released route; no guessed
offset is applied. The 1.372 mm bin spacing is neither resolution nor uncertainty.
A first threshold crossing can reflect ringing.

This work does not establish new hardware measurements, arbitrary-wall imaging,
hidden solid geometry or an adaptive-method advantage. The paper already proposes
adaptive selection. Existing room/simulation failures remain in the
[frozen room state](https://github.com/nazeeh111/EchoSight/blob/main/STATE.md)
and [evaluation guide](EVALUATION.md); the new route does not erase those results.

## Inspect a pixel profile and threshold sensitivity

Select a pixel on the axial slice image, or focus it and use arrow keys. The linked curve uses the existing 8-bit, globally normalized display frames in the approximately 1.0–1.7 m source-depth window. Moving the depth slider moves its amber slice marker. The curve adds no measurements or interpolated voxels.

The table uses the full-precision, full reconstructed volume before display quantization. It reports the first strict crossing above the global volume maximum divided by each fixed divisor **3, 4, 4.5, 5 and 6**, plus the first full-volume axial maximum. The default 4.5 rule agrees with `depth_m.npy`. Native zero-based indices are retained in `threshold-diagnostics.json`; displayed source bins count from 1. Reversed spatial display axes still point to the original `volume.npy` indices.

A crossing or maximum outside the plotted window is labeled **outside**, rather than clipped or treated as missing. Missing crossings remain **unknown**. The range across detected rules is threshold sensitivity; the summary also counts rules with no crossing. This is not confidence, physical surface truth, uncertainty or resolution. An all-zero profile has no detected return, even though the mathematical first-maximum index is 0.

Crossing markers come from native precision. A rounded display curve can appear to cross at a different bin. The diagnostic grid's schema, size and SHA-256 are bound in `report.json`; no new FFT or change to the reconstruction is required for this inspection. This feature has no validated reliability advantage.
