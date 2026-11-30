id        : C3D-RETENTION-DECISION
timestamp : 2026-11-28T03:44:06Z
commit    : 53fe04a
command   : manual close-out decision after reviewing evidence/storage/retention_20261127T155958Z.txt
result    : PASS (decision: keep production retention in dry-run for v1.0-demo)
owner     : lois / vio

## Decision

Production retention stays in dry-run for the `v1.0-demo` freeze:

```text
apply_retention = []
```

Bronze-only deletion was considered, but the demo still depends on the sparse
bronze/silver history and the close-out window is too short to prove a safe
production delete. The delete path remains proven on the fixture table
`silver.c3c_retention_probe`:

- cutoff: 2026-11-13
- rows before/after: 3 / 2
- expected after: 2
- result: PASS

## Why this is acceptable

- Retention policy is defined: bronze 14 days, silver 30 days, gold 90 days.
- Production dry-run reports zero old partitions/rows in the current gold set.
- The destructive path is exercised on a disposable fixture, not demo history.
- Snapshot expiry and orphan removal are separately evidenced and applied.

## Follow-up

If a reviewer requires a production apply before grading, start with bronze only
after taking a fresh backup and confirming the replay window. Do not delete the
demo history blindly.

Evidence reviewed:
- `evidence/storage/retention_20261127T155958Z.txt`
- `evidence/storage/compaction_20261127T155958Z.json`
- `evidence/storage/orphans_20261127T195612Z.json`
