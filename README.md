# EchoSight

Reconstruct a scene from published ultrasound measurements, inspect native depth slices, and retain the arrays and source provenance. PHANTOM is this measured non-line-of-sight imaging direction inside EchoSight. The room-recording backend and simulated room demo remain separate routes.

[Inspect the published measured case](https://nazeeh111.github.io/EchoSight/) · [Check the saved data](#install-the-backend) · [Reproduce it from the official input](docs/MEASURED_NLOS.md#exact-input-and-execution) · [Read the method and limits](docs/MEASURED_NLOS.md#method-evidence-and-limits)

![Actual measured ultrasound scene reconstructed with the published native-grid method](docs/assets/nlos-fig2-measured.png)


*Actual external measured data, ported from the released method. H, dinosaur and resolution star from Li et al. (2025), CC BY 4.0. [Reproduce this case](docs/MEASURED_NLOS.md).*

## Choose a route

- **[Measured NLOS / PHANTOM](https://nazeeh111.github.io/EchoSight/):** inspect the hosted reconstruction and native axial slices. [Reproduce the exact official input](docs/MEASURED_NLOS.md) to retain volume, depth, amplitude and source hashes.
- **[Local recording workspace](docs/WORKSPACE.md):** import original recordings, edit calibration with revision checks, and run/recover/cancel jobs with their actual backend results.

<details>
<summary>Additional room viewers and backend routes</summary>

- [Backend result viewer](demo/results.html): scene JSON, supported patches, linked echoes and separate hypotheses.
- [Room-recording backend](docs/USAGE.md): lossless inputs, calibration, supported surface patches, reference-based materials and export/replay.
- [Room demo](https://github.com/nazeeh111/EchoSight/tree/main/demo): a supplied model and simulated scan. It does not connect phones or process acoustic measurements.

</details>

## A separate synthetic room case

**Original recordings stay intact; interpretations are recomputed.** In the actual synthetic workspace case, five views remain ambiguous and twelve support six partial patches. The archive preserves every WAV, while import quarantines saved geometry until a fresh replay. [Inspect the complete worked case, source-bound plot and reopenable archive](docs/presentation/README.md).

<picture>
 <source media="(max-width: 600px)" srcset="docs/presentation/echo-support-mobile.png">
 <img src="docs/presentation/echo-support.png" alt="Separate synthetic room case: native processed echo response and actual reflection-support hulls, with ambiguous five-view and partial twelve-view results. Original WAV bytes survive archive export and replay." width="100%">
</picture>

## Install the backend

Use macOS or Linux with Python 3.12. The recording store needs POSIX file
locking. This checkout is `0.3.4.dev0`. Install it to inspect a **saved measured
result** before downloading the much larger original recording.

```sh
git clone https://github.com/nazeeh111/EchoSight.git
cd EchoSight
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install .
echosight nlos-thresholds --pixel 35 39
```

At display row **35**, column **39**, four of five rules detect a crossing.
The reported bins are **unknown, 907, 906, 890, 888**. Their 19-bin span is
the largest among pixels detected by at least two rules. Inspect the
[corresponding profile](https://nazeeh111.github.io/EchoSight/#pixel=35,39)
or [export the entire grid](docs/MEASURED_NLOS.md#compare-the-five-thresholds).
The native array position is `volume[:, 19, 15]`.

The installed comparison reads a pinned 149,508-byte [published derivative](https://github.com/nazeeh111/EchoSight/blob/02973b002af047e7a6fc74f355021ae54826471a/threshold-diagnostics.json).
It does no reconstruction or network transfer. Of 3,025 pixels, 431 appear
under all five rules, 326 under some rules and 2,268 under none. The rules
share the same reconstruction, so this sensitivity check cannot estimate
physical uncertainty.

For the separate local recording workspace, run
`echosight serve --root work/store --port 8766 --ui` and open the printed
address. The [historical v0.3.3 wheel](https://github.com/nazeeh111/EchoSight/releases/tag/v0.3.3)
also includes the workspace. It predates the threshold comparison and bounded
observation cache. The source checkout includes the tests, Blender assets and
frozen room evidence.

## Reconstruct measured ultrasound


Obtain the [exact official input](docs/MEASURED_NLOS.md#exact-input-and-execution) yourself. This fixed **55 × 55 × 25,000** case estimates **6 GiB** working memory. No data are downloaded automatically. Add `--estimate-only` to verify the input and inspect resource estimates without decoding or creating output.

```sh
mkdir -p work
echosight nlos-fig2 --input /your/data/2024_2_29_22_26_32641_star_dig_H.mat \
  --output work/fig2 --preset li2025-fig2-phase-native \
  --sample-rate-hz 1000000
```

Use a new output directory. Open its self-contained `inspection.html` to scrub native depth bins and inspect a pixel’s amplitude profile, source-array location and threshold sensitivity. The displayed source-depth coordinates are not registered to the room frame; absolute depth calibration remains unresolved. The 1.372 mm bin spacing is not a resolution or uncertainty measurement. Crossings use full-precision arrays; the displayed curve is quantized. `report.json` records provenance, resource use and artifact hashes; NumPy arrays retain full precision. [Method, evidence and limits](docs/MEASURED_NLOS.md#method-evidence-and-limits) distinguish this released-code baseline from calibrated room geometry and future adaptive work.

## Other local routes

Generate and process twelve **synthetic** room recordings, or start the separate recording API:

```sh
python -m echosight demo work/room --seed 1 --captures 12
python -m echosight inspect work/room/result.json
python -m echosight serve --root work/store --port 8766 --ui
```

Open the printed processing-workspace address. The UI is opt-in and stays on loopback; omit `--ui` for the native-client-only API. [Workspace instructions and recovery](docs/WORKSPACE.md).

The local server reuses eligible recording-derived observations in a bounded, process-local memory cache. It rechecks recording inputs and recomputes geometry and interpretation; restarting the server clears the cache while the recording store remains. [Cache scope and provenance](docs/WORKSPACE.md#reusing-observation-processing).

The room-recording workflow uses one fixed sound source and surveyed microphone positions. Its JSON geometry and evidence do not drive the animated room demo. [Recording inputs, calibration and replay](docs/USAGE.md).

From a full Git checkout, open the simulated room demo with Python's standard library:

```sh
python3 demo/server.py --open
```

Its confidence labels, echo directions and material/color estimates are simulated. [Demo controls and optional local Qwen/Ollama assistant](https://github.com/nazeeh111/EchoSight/blob/main/demo/README.md), [model provenance](https://github.com/nazeeh111/EchoSight/blob/main/demo/MODEL.md). The assistant performs no acoustic measurements; the demo works without it. An additional [Blender room animation](https://github.com/nazeeh111/EchoSight/blob/main/examples/rooms/room_2_final_animated.blend) remains available in the repository.

## Checks

[![Checks](https://github.com/nazeeh111/EchoSight/actions/workflows/ci.yml/badge.svg?branch=backend%2Fimplementation)](https://github.com/nazeeh111/EchoSight/actions/workflows/ci.yml)

From a full Git checkout, with the virtual environment active:

```sh
python -m pip install -r requirements-test.txt
python -m unittest discover -s tests -v
python -m unittest discover -s demo -p 'test_*.py' -v
# Node.js 24, no npm packages needed:
node --experimental-vm-modules --test tests/demo-*.test.mjs
python -m evaluation.run --output work/held-out
python -m evaluation.run --extended --output work/held-out-extended
```

HTTP tests need temporary loopback ports. Scientific evaluations exit nonzero when their frozen criteria fail; passing software tests does not establish physical accuracy. [Evaluation guide](docs/EVALUATION.md).

## Scientific status

Controlled synthetic demonstrations recover room surfaces. Harder synthetic cases and external measured-room replays retain failures. Physical validation with our phones and laptop remains pending, and full scientific acceptance has not been met. The [frozen room state and evidence](https://github.com/nazeeh111/EchoSight/blob/main/STATE.md) preserve those results. The measured Figure 2 route does not promote the room pipeline's acceptance status.

Surface patches describe observed acoustic support, not complete wall edges or safe free space. Backend material comparisons require supplied reference profiles and can return unknown. Sound does not measure optical color; backend colors use supplied contextual palettes. The demo's visual estimates are separate from these research outputs.

## Documentation

- [Documentation index](docs/README.md)
- [API routes and errors](docs/API.md), [frontend contract](docs/FRONTEND_HANDOFF.md), [schemas](schemas/) and [backend result examples](examples/frontend/)
- [Materials and appearance](docs/MATERIALS_APPEARANCE.md), [hardware acceptance](docs/HARDWARE_ACCEPTANCE.md) and [source/license provenance](docs/SOURCES.md)

Keep generated recordings and local experiments in ignored `work/`. The full repository retains frozen scientific results and failure evidence in `evidence/`.

## Reuse permissions

The 19 original Python backend files [listed in the scope](echosight/LICENSE_SCOPE.json) use the [MIT License](echosight/LICENSE). The [scope notice](echosight/LICENSE_SCOPE.txt) preserves the PHANTOM adaptation's CC BY 4.0 terms and upstream notices. Room assets and other unlisted material are outside this MIT grant.
