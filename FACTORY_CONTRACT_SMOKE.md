# Factory contract smoke test

Run from AGQE with Python and Node.js installed, using clean local checkouts of the public factories at these exact revisions:

- FPS: d9a3a762f853b337ccde060f3a1a34d4a7337a82
- Platform: 0f23a1a48503a8d2259baf463e0bf8337683ca60

`python factory_contract_smoke.py /path/to/fps /path/to/platform`

Generates three seeds per factory and independently validates the six snapshots. This is a read-only contract smoke test, not a rendering or playability test. No network access or automatic checkout is performed by the script. Only run with trusted factory source. CI executes this test against pinned candidate revisions; passing does not authorize promotion.
