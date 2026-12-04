#!/usr/bin/env python3
"""Verify that refactored tests keep the intent and assertions of the old tests.

Format and procedure: references/test-inventory.md. Standard library only.

Usage:
  python verify_inventory.py --check INVENTORY.json [--collected LIST.txt]
  python verify_inventory.py BEFORE.json AFTER.json [--collected AFTER_LIST.txt]

Exit code 1 on any ERROR, 0 otherwise. NOTE lines are for the agent's intent review.
"""
import argparse
import json
import sys
from pathlib import Path

SCHEMA = "speedup-tests/test-inventory@1"
REQUIRED = ("id", "intent", "subject", "asserts")


def load(path: str, errors: list) -> dict:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as e:
        errors.append(f"{path}: cannot read JSON: {e}")
        return {}
    if data.get("schema") != SCHEMA:
        errors.append(f"{path}: 'schema' must be {SCHEMA!r}")
    tests = data.get("tests")
    if not isinstance(tests, list):
        errors.append(f"{path}: 'tests' must be a list")
        return {}
    by_id = {}
    for i, t in enumerate(tests):
        if not isinstance(t, dict):
            errors.append(f"{path}: tests[{i}] is not an object")
            continue
        missing = [k for k in REQUIRED if not t.get(k)]
        if missing:
            errors.append(f"{path}: tests[{i}] ({t.get('id', '?')}) missing {', '.join(missing)}")
        tid = t.get("id")
        if not tid:
            continue
        if tid in by_id:
            errors.append(f"{path}: duplicate id {tid}")
        asserts = t.get("asserts") or []
        keys = [a.get("key") for a in asserts if isinstance(a, dict)]
        if any(not k for k in keys) or len(keys) != len(asserts):
            errors.append(f"{path}: {tid}: every assert needs a 'key'")
        t["_keys"] = {k for k in keys if k}
        by_id[tid] = t
    data["_by_id"] = by_id
    return data


def check_collected(path: str, inv: dict, label: str, errors: list) -> None:
    try:
        lines = Path(path).read_text(encoding="utf-8-sig").splitlines()
    except OSError as e:
        errors.append(f"{path}: cannot read: {e}")
        return
    collected = {ln.strip() for ln in lines if ln.strip() and not ln.lstrip().startswith("#")}
    ids = set(inv.get("_by_id", {}))
    for tid in sorted(collected - ids):
        errors.append(f"collected test not in {label} inventory: {tid}")
    for tid in sorted(ids - collected):
        errors.append(f"{label} inventory test not found by the runner: {tid}")


def verify(before: dict, after: dict, errors: list, notes: list) -> None:
    old, new = before.get("_by_id", {}), after.get("_by_id", {})

    carriers = {}  # old id -> list of new tests that carry it forward
    for nid, t in new.items():
        sources = t.get("maps_from") or []
        if not isinstance(sources, list):
            errors.append(f"{nid}: 'maps_from' must be a list")
            continue
        for src in sources:
            if src not in old:
                errors.append(f"{nid}: maps_from {src} is not in the before inventory")
            else:
                carriers.setdefault(src, []).append(t)
        if nid in old and t not in carriers.setdefault(nid, []):
            carriers[nid].append(t)
        if nid not in old and not sources:
            notes.append(f"new test (maps from nothing): {nid}")

    retired = {}
    for r in after.get("retired") or []:
        rid = r.get("id") if isinstance(r, dict) else None
        if not rid:
            errors.append("retired entry without an id")
            continue
        if rid not in old:
            errors.append(f"retired {rid} is not in the before inventory")
        if not r.get("reason") or not r.get("approved_by"):
            errors.append(f"retired {rid} needs 'reason' and 'approved_by' (the person, not the agent)")
        retired[rid] = r

    for oid, ot in old.items():
        carried = carriers.get(oid, [])
        if not carried:
            if oid not in retired:
                errors.append(f"lost test: {oid} is not in the after inventory, not mapped, not retired")
            continue
        if oid in retired:
            errors.append(f"{oid} is both retired and carried forward")
        kept = set().union(*(t["_keys"] for t in carried))
        for key in sorted(ot["_keys"] - kept):
            errors.append(f"lost assertion: {oid} -> {key}")
        if ot.get("critical") and not all(t.get("critical") for t in carried):
            weak = [t["id"] for t in carried if not t.get("critical")]
            errors.append(f"critical test {oid} carried by non-critical test(s): {', '.join(weak)}")
        for t in carried:
            for field in ("intent", "subject", "setup"):
                if (ot.get(field) or "") != (t.get(field) or ""):
                    notes.append(f"{field} changed: {oid} -> {t['id']}: {ot.get(field)!r} -> {t.get(field)!r}")
        extra = kept - ot["_keys"]
        if extra and len(carried) == 1:
            notes.append(f"more assertions: {oid} -> {carried[0]['id']}: +{', '.join(sorted(extra))}")

    crit = lambda inv: sum(1 for t in inv.values() if t.get("critical"))
    keys = lambda inv: sum(len(t["_keys"]) for t in inv.values())
    notes.append(
        f"summary: tests {len(old)} -> {len(new)}, critical {crit(old)} -> {crit(new)}, "
        f"assertion keys {keys(old)} -> {keys(new)}, retired {len(retired)}"
    )


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", metavar="INVENTORY", help="validate one inventory only")
    p.add_argument("--collected", metavar="LIST", help="runner's test list, one id per line")
    p.add_argument("files", nargs="*", metavar="BEFORE AFTER")
    a = p.parse_args()

    errors, notes = [], []
    if a.check:
        inv = load(a.check, errors)
        if a.collected:
            check_collected(a.collected, inv, "the", errors)
        notes.append(f"summary: {len(inv.get('_by_id', {}))} test(s) in {a.check}")
    elif len(a.files) == 2:
        before, after = load(a.files[0], errors), load(a.files[1], errors)
        if a.collected:
            check_collected(a.collected, after, "after", errors)
        if before and after:
            verify(before, after, errors, notes)
    else:
        p.error("give --check INVENTORY or BEFORE AFTER")

    for e in errors:
        print(f"ERROR {e}")
    for n in notes:
        print(f"NOTE  {n}")
    print("FAILED: coverage or intent may be lost" if errors else "OK: every old test and assertion is carried forward")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
