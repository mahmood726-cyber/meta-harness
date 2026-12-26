

## B1 split, 2026-10-15

Git staging/commits blocked: the linked worktree metadata is outside the writable workspace; index.lock creation was denied. No push attempted. Candidate file lists, exact commit messages, row-7 patch and test runs are preserved under .codex_logs/b1_*.

The initial A suite had 74 passed, 2 failed, 30 errors. Pytest temp errors require --basetemp inside the workspace. Pre-existing generated review data already omits row 7, so the A preservation/census tests do not match the intended A state. The legacy row-7 cache entry was restored; the pre-existing cache file is backed up locally. Generated reviews were not edited.

B candidate: 107 passed in 472.24s with workspace-local pytest basetemp. A route/registry/tests restored afterward. A needs rerun against the correct generated-review baseline; Git permission blocker remains. No commit SHAs created.
