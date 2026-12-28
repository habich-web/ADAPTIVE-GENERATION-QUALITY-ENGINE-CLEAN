# Adaptive Generation Quality Engine (AGQE)

AGQE analyzes evidence from procedural game generation. Its Python modules cover
seeded comparisons, route and gameplay checks, performance summaries, and
screenshot metrics. This repository is a clean source snapshot of AGQE 3.6,
not a promotion gate or a documented integration with a live game.

## Local verification

Use Python 3.12. To include the image checks, install the same Pillow version
used in CI, then run the test suite:

```sh
python -m pip install Pillow==12.3.0
python -m unittest discover
```

CI uses synthetic fixtures. It does not need secrets, user captures or game
binaries. Optional local runner adapters execute explicitly selected programs:
use only trusted executables. Reports do not establish device performance or
playthrough quality beyond the scope of the supplied evidence.

## Browser playtester evidence

The read-only importer validates an unextracted Platform Factory
`platform-factory-browser-visual-evidence` ZIP against its supplied SHA-256,
standalone stage JSON, summary and attempt CSV. Supply the revision, run ID and
expected case list from a separately trusted CI record (do not derive the
expected coverage solely from the archive itself).

```sh
python platform_playtester_ingest.py evidence.zip --sha256 <digest> --revision <commit> --run-id <run-id> --expected-case forest-42-skybound
```

Repeat `--expected-case` for every expected stage. Omitting that flag reports
observed coverage only. The command never extracts files or authorizes a
release; `validation=PASS` means the archive's records are consistent, while
`status=NOT_VERIFIED` and `producer_authenticated=false` prevent a caller-supplied
digest from being mistaken for provenance or full campaign certification.

No open-source license is granted in this repository.

## FPS Factory device-context adapter

`fps_device_context.py` parses the explicit OpenGL vendor/renderer/version,
drawable pixel size, swap interval, camera/room, FOV and both reported seeds
from a Retro FPS Factory benchmark context record. Unknown device values,
unverified drawable/swap values, duplicate records, invalid numbers and
unsupported resolutions fail closed.

Known software-renderer signatures such as `GDI Generic`, `llvmpipe`,
`softpipe` and `SwiftShader` are flagged as
`renderer_classification=software_candidate`. Other renderer names remain
`unclassified`; they are never assumed to prove hardware acceleration.
`hardware_acceleration_verified` remains false because the text record alone
cannot attest the active GPU path. All results remain fail-closed.

`parse_fps_device_context(text)` returns a comparison context compatible with
`fps_runtime_comparison.py`. `bind_fps_evidence(...)` can attach a source
revision, workflow run ID, CSV SHA-256 and evidence ZIP SHA-256. These values
are caller-supplied identity only: they do not authenticate the producer.
The result remains `status=NOT_VERIFIED` and
`promotion_authorized=false` until a separately trusted CI record verifies
the artifact-to-run relationship and all benchmark comparison requirements.

The parser requires exactly one device record and one context record. Each required
context key must occur exactly once; camera coordinates and numeric settings must
be finite, and both run and level seeds are retained separately. The binding
helper rejects boolean or nonpositive run IDs and malformed revision or SHA-256
strings. These checks validate structure and identity only; they do not prove
that the values came from the claimed workflow.

The adapter does not execute a game, extract archives, change runtime settings,
or promote a build. Tests use synthetic records only.

## CPU/GPU wall-buffer comparison adapter

`fps_vbo_report.validate_vbo_report(report, expected_executable_sha256)` checks the
fixed-camera CPU/GPU/GPU/CPU summary produced by the experimental FPS Factory
benchmark. Pass the parsed JSON object and the independently recorded executable
SHA-256. It checks timing arithmetic, camera/device records, measured cache hits,
buffer limits and architecture counts; it preserves fallback counts. The summary
alone cannot authenticate the raw logs, prove visual parity or demonstrate true
hardware acceleration. A successful validation therefore remains NOT_VERIFIED
with promotion disabled.

## Evidence interpretation

| Evidence | What it can establish | What it cannot establish alone |
| --- | --- | --- |
| Synthetic fixtures | Validator regression coverage | Real gameplay quality |
| Browser stage archive | Consistency of supplied stage records | Authenticated producer or full campaign completion |
| FPS device context | Reported device and comparison settings | Verified hardware acceleration |
| Fixed-camera VBO summary | Consistency of reported timing and buffer metrics | Visual parity or interactive gameplay FPS |

Keep these evidence categories separate when comparing factory releases. A passing
structural check is not a release approval. Missing runtime evidence must not be
reported as a measured improvement.
