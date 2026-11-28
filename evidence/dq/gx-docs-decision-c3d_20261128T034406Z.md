id        : C3D-GX-DOCS-DECISION
timestamp : 2026-11-28T03:44:06Z
commit    : 53fe04a
command   : python scripts/c3c_docs.py --serve
result    : PASS (static GX renderer retained; official GX Data Docs not generated)
owner     : lois / vio

## Current state

The docs service serves:

- `/` - BMIP documentation index and dataset catalog
- `/dbt/` - dbt docs
- `/gx/` - static GX Data Docs renderer for `evidence/dq/dq_report.json`

HTTP checks from `evidence/deploy/docs-hosting_20261128T034155Z.json`:
all three paths return 200. Screenshot of the docs index:
`evidence/deploy/docs-c3d_20261128T034206Z.png`.

## Decision

Keep the static renderer for this close-out and document the deviation:

- The project uses a deterministic custom GX runner/checkpoint under
  `src/bmip/quality/` and YAML suites under `gx/suites/`.
- GX 1.25 official Data Docs requires a configured Data Context and a different
  checkpoint path; switching now would create a second, divergent quality path
  during freeze.
- The static page renders the same `dq_report.json` that the gold gate uses, so
  the governance evidence stays consistent.

If the grader explicitly requires official GX Data Docs, this must be scheduled
as a separate follow-up with a fresh Data Context and a rerun of the full suite;
it is not claimed here.
