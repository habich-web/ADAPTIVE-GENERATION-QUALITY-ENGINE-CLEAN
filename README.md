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

No open-source license is granted in this repository.
