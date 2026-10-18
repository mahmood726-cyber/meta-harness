# G1 tracker membership guard

All four tracker writers use `g1_tracker.write_tracker`, which locks a topic,
compares its existing count and trial keys, and atomically replaces it only after
the check passes. A refusal exits nonzero and names the topic and sorted lost IDs.
Schema-v1 rows use `label` when no explicit `id` exists. A count reduction is
protected independently of membership, and `N_comparator_trials` must equal the number
of trial rows; a non-object trial row is a clean refusal. Every refusal is one
`REFUSED tracker <topic>: ...` line. No output data or acknowledgement is generated
by the guard. A lock (`<topic>.json.lock`) that already exists fails closed with a
message naming its path: it may be stale from a killed writer, and must be removed by
hand only after checking that no writer is running; the guard never deletes it.
The writer keeps the previous file's trailing-newline convention (a new file gets none,
like the committed trackers), so regenerating an unchanged tracker is byte-identical;
`default=` is passed through to `json.dump` (the SGLT2 lane uses `default=str`).

`tracker_acknowledgements` in `docs/ratchet_acknowledgements.json` accepts a reviewed
entry with `topic` (or `page`, the tracker path), `lost_ids` (exact sorted array),
`base_count`, `new_count`, `base_sha256`, `reason`, `when_utc`, and `by`. Counts must
match exactly. `base_sha256` is the sha256 of the exact tracker bytes being shrunk (the
file on disk for a writer, the main blob for verify_all) and is printed in each refusal;
an acknowledgement cannot be replayed against any other version. No blanket bypass exists.

The verify_all limb compares both committed HEAD and working copies against local
`main` (or `origin/main` when no local main exists), with each version's own acknowledgements. Missing both main refs, absent baselines,
invalid JSON or malformed tracker records fail closed. Deleted trackers are compared
as zero trials. Only the G1 subtree is enumerated with git ls-tree; no status/diff is used.

| Item | Static or dynamic | Source |
| --- | --- | --- |
| Guard and acknowledgement field rules (incl. base_sha256 binding) | Static | harness/tracker_ratchet.py |
| Counts and trial keys | Dynamic | Existing/proposed tracker JSON |
| Verification baseline | Dynamic | Resolved local main (else origin/main) commit |
| Regression plant rows | Dynamic | Held tocilizumab tracker, sliced or relabelled only in temporary test files |

A writer protects the existing local file; verify_all separately catches committed
or working-file drops against main, including writes outside these entry points.

## Known limits

- Lane ownership of lane-owned trackers is not enforced: the guard protects membership only, so any writer may rewrite a lane's tracker if no trial is lost.
- Trial identity is `id` or else `label`, so adding an `id` to a row or changing a label's case is reported as a lost trial (fails closed, needs an acknowledgement).
- One refusal aborts the multi-topic loop in `g1_tracker.main`, so later topics in the same run are not written (fails closed).
- The verify_all limb costs about 300 s and prefers local `main` over `origin/main` when both exist, so a stale local main is the baseline.
