# Factory contract smoke test

Run from AGQE with Python and Node.js installed, using clean local checkouts of the public factories at these exact revisions:

- FPS: 1193abd8a54e4b97e59ab036102b16ad12865671
- Platform: 0f23a1a48503a8d2259baf463e0bf8337683ca60

`python factory_contract_smoke.py /path/to/fps /path/to/platform`

Generates three seeds per factory and independently validates the six snapshots. This is a read-only contract smoke test, not a rendering or playability test. No network access or automatic checkout is performed by the script. Only run with trusted factory source. CI execution of this cross-repository test is not yet configured.
