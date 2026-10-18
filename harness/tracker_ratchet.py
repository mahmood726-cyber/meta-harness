"""Fail-closed G1 membership ratchet shared by writers and verify_all.

tracker_acknowledgements in docs/ratchet_acknowledgements.json require topic
(or page), exact lost_ids, base_count, new_count, base_sha256 (sha256 of the exact
tracker bytes being shrunk), reason, when_utc, and by.
Labels are the schema-v1 trial keys; explicit id fields are protected as well.
"""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

ACK = "docs/ratchet_acknowledgements.json"
DIRECTORY = "outputs/k_gap/g1"


def inventory(record):
    n = record["N_comparator_trials"]
    rows = record["trials"]
    if type(n) is not int or n < 0 or not isinstance(rows, list):
        raise ValueError("invalid comparator count/trials")
    if n != len(rows):
        raise ValueError(f"N_comparator_trials={n} but {len(rows)} trial rows")
    ids = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError(f"trial row is {type(row).__name__}, not an object")
        key = row.get("id") or row.get("label")
        if not isinstance(key, str) or not key.strip() or key in ids:
            raise ValueError("missing or duplicate trial id/label")
        ids.add(key)
    return n, ids


def compare(old, new, topic, registry, base_bytes):
    """Return unprefixed refusal reasons; base_bytes are the exact old tracker bytes."""
    before, old_ids = inventory(old)
    after, new_ids = inventory(new)
    lost = sorted(old_ids - new_ids)
    if after >= before and not lost:
        return []
    base_sha = hashlib.sha256(base_bytes).hexdigest()
    for ack in registry.get("tracker_acknowledgements", []):
        if not isinstance(ack, dict):
            continue
        if not all(isinstance(ack.get(k), str) and ack[k].strip()
                   for k in ("reason", "when_utc", "by")):
            continue
        if ((ack.get("topic") == topic or ack.get("page") == f"{DIRECTORY}/{topic}.json")
                and ack.get("lost_ids") == lost
                and type(ack.get("base_count")) is int and ack["base_count"] == before
                and type(ack.get("new_count")) is int and ack["new_count"] == after
                and ack.get("base_sha256") == base_sha):
            return []
    return [f"N {before} -> {after}; lost_ids={json.dumps(lost)}; base_sha256={base_sha}"]


def write_tracker(path, record, root, default=None):
    path = Path(path)
    topic = path.stem
    tmp = None
    acquired = False
    # Exclusive per-topic lock covers read/compare/replace across all shared writers.
    lock = path.with_suffix(path.suffix + ".lock")
    try:
        try:
            handle = lock.open("x", encoding="utf-8")
        except FileExistsError:
            raise ValueError(f"lock {lock} exists: another writer may be running, or it is stale from a "
                             "killed writer and must be removed by hand after checking no writer is running"
                             ) from None
        with handle:
            acquired = True
            try:
                if record.get("slug") != topic:
                    raise ValueError("topic slug differs from output filename")
                inventory(record)
                newline = False  # new files follow the committed trackers: no trailing newline
                if path.exists():
                    ack = Path(root) / ACK
                    registry = json.loads(ack.read_text(encoding="utf-8")) if ack.exists() else {}
                    base_bytes = path.read_bytes()
                    newline = base_bytes.endswith(b"\n")
                    reasons = compare(json.loads(base_bytes.decode("utf-8")), record, topic, registry, base_bytes)
                    if reasons:
                        raise ValueError("; ".join(reasons))
                with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n",
                                                 dir=path.parent, suffix=".tmp", delete=False) as fh:
                    tmp = Path(fh.name)
                    json.dump(record, fh, indent=1, ensure_ascii=False, default=default)
                    if newline:
                        fh.write("\n")
                os.replace(tmp, path)
            finally:
                if tmp is not None:
                    tmp.unlink(missing_ok=True)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        # A competing writer's lock must never be removed by this process.
        raise SystemExit(f"REFUSED tracker {topic}: {exc}") from exc
    finally:
        if acquired:
            lock.unlink(missing_ok=True)


def _git(root, *args, raw=False):
    result = subprocess.run(["git", *args], cwd=root, capture_output=True)
    if result.returncode:
        raise ValueError(f"git {' '.join(args)}: {result.stderr.decode('utf-8', 'replace').strip()}")
    return result.stdout if raw else result.stdout.decode("utf-8", errors="strict")


def check(root, base_ref=None):
    """Compare committed HEAD and working files separately against main; never HEAD~1."""
    try:
        candidates = [base_ref] if base_ref else ["main", "origin/main"]
        base = None
        for candidate in candidates:
            try:
                base = _git(root, "rev-parse", "--verify", candidate + "^{commit}").strip()
                break
            except ValueError:
                continue
        if not base:
            raise ValueError("cannot resolve main or origin/main tracker baseline")
        head = _git(root, "rev-parse", "--verify", "HEAD^{commit}").strip()
        def paths(ref):
            return {p for p in _git(root, "ls-tree", "-r", "--name-only", ref, "--", DIRECTORY + "/").splitlines()
                    if p.endswith(".json")}
        base_paths, head_paths = paths(base), paths(head)
        if not base_paths:
            raise ValueError("main has no G1 tracker baseline")
        def raw_blob(ref, path):
            return _git(root, "show", f"{ref}:{path}", raw=True)
        def blob(ref, path):
            return json.loads(raw_blob(ref, path).decode("utf-8"))
        def registry(ref):
            exists = _git(root, "ls-tree", "--name-only", ref, "--", ACK).strip()
            return blob(ref, ACK) if exists else {}
        committed_ack = registry(head)
        ack_path = Path(root) / ACK
        working_ack = json.loads(ack_path.read_text(encoding="utf-8")) if ack_path.exists() else {}
        reasons = []
        for path in sorted(base_paths):
            old_bytes = raw_blob(base, path)
            old = json.loads(old_bytes.decode("utf-8"))
            topic = Path(path).stem
            empty = {"N_comparator_trials": 0, "trials": []}
            committed = blob(head, path) if path in head_paths else empty
            local = Path(root) / path
            working = json.loads(local.read_text(encoding="utf-8")) if local.exists() else empty
            for name, new, ack in (("HEAD", committed, committed_ack), ("worktree", working, working_ack)):
                reasons.extend(f"{name}: REFUSED tracker {topic}: {r}"
                               for r in compare(old, new, topic, ack, old_bytes))
        return not reasons, [f"TARGET tracker_ratchet: {candidate}={base} HEAD={head}", *reasons]
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        return False, [f"COULD-NOT-EXECUTE tracker_ratchet: {exc}"]
