"""Read-only evidence reconciliation. Run with python -m ariadne.independent_research."""
import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def number(value, signed=False):
    require(type(value) is int and (signed or value >= 0), "expected integer units")
    return value


def key(value):
    require(isinstance(value, str) and value and value == value.strip(), "invalid identifier")
    return value


def day(text):
    require(date.fromisoformat(key(text)).isoformat() == text, "expected ISO date")
    return text


def digest(value):
    data = json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))
    return hashlib.sha256(data.encode()).hexdigest()


def unique_pairs(pairs):
    result = {}
    for k, v in pairs:
        require(k not in result, "duplicate JSON key")
        result[k] = v
    return result


def load(path):
    with Path(path).open("rb") as f:
        data = f.read(16_000_001)
    require(len(data) <= 16_000_000, "snapshot too large")
    return json.loads(data, object_pairs_hook=unique_pairs)


def combinations(values, target):
    """Count single rows and unordered distinct row pairs in linear expected time."""
    number(target)
    counts = defaultdict(int)
    single = pairs = 0
    patterns = set()
    for value in values:
        diff = target - number(value)
        single += int(value == target)
        if diff in counts:
            pairs += counts[diff]
            patterns.add(tuple(sorted((value, diff))))
        counts[value] += 1
    return {"single_rows": single, "row_pairs": pairs, "amount_pairs": len(patterns)}


def overlap(first, second):
    """Maximum equal-size row pairings. No inference about the identity of the rows."""
    left = Counter(number(x) for x in first)
    right = Counter(number(x) for x in second)
    matched = left & right
    unique = [v for v in matched if left[v] == right[v] == 1]

    def totals(counts):
        return {"rows": sum(counts.values()), "units": sum(k * n for k, n in counts.items())}

    return {"maximum_equal": totals(matched),
            "unique_in_both": {"rows": len(unique), "units": sum(unique)},
            "left_excess": totals(left - right), "right_excess": totals(right - left)}


def reconcile(doc):
    require(doc["version"] == 1 and type(doc["version"]) is int, "unsupported version")
    sources = doc["sources"]
    require(isinstance(sources, dict) and sources, "source map required")
    for sid, source in sources.items():
        key(sid)
        key(source["locator"])
        if "sha256" in source:
            h = key(source["sha256"])
            require(len(h) == 64 and set(h) <= set("0123456789abcdef"), "invalid digest")
    result = {"version": 1, "snapshot": digest(doc), "case_id": key(doc["case_id"]),
              "source_digests": {sid: digest(s) for sid, s in sources.items()},
              "events": [], "accounts": [], "holdings": [], "schedules": []}

    def rows(section):
        used = set()
        for row in doc.get(section, []):
            rid = key(row["id"])
            require(rid not in used, "duplicate row id")
            used.add(rid)
            require(key(row["source"]) in sources, "unknown source")
            yield row

    # An amendment needs an explicit event key and revision, never a name match.
    groups = defaultdict(list)
    for r in rows("events"):
        day(r["effective"])
        day(r["filed"])
        key(r["series"])
        number(r["revision"])
        number(r["change"], True)
        number(r["reported_close"])
        groups[key(r["event"])].append(r)
    sequence = []
    for eid, versions in groups.items():
        require(len(set((r["series"], r["effective"]) for r in versions)) == 1,
                "event identity changed")
        latest = max(r["revision"] for r in versions)
        heads = [r for r in versions if r["revision"] == latest]
        require(len({(r["change"], r["reported_close"]) for r in heads}) == 1,
                "conflicting active versions")
        winner = max(heads, key=lambda r: (r["filed"], r["id"]))
        sequence.append((winner, sorted(r["id"] for r in versions if r is not winner)))
    balances = {key(k): number(v) for k, v in doc.get("opening", {}).items()}
    for r, excluded in sorted(sequence, key=lambda t: (t[0]["series"], t[0]["effective"],
                                                        t[0]["event"])):
        s = r["series"]
        balances[s] = number(balances[s] + r["change"])
        result["events"].append({"event": r["event"], "used": r["id"], "excluded": excluded,
                                 "source": r["source"], "computed_close": balances[s],
                                 "reported_minus_computed": r["reported_close"] - balances[s]})

    # Period-end balances are stocks. Never label changes as payments.
    prior = {}
    for r in sorted(rows("accounts"), key=lambda a: day(a["as_of"])):
        group = key(r["entity"]), key(r["unit"])
        metrics = {key(k): number(v, True) if v is not None else None
                   for k, v in r["balances"].items()}
        old, prev = prior.get(group, (None, {}))
        require(not old or old["as_of"] != r["as_of"], "duplicate period in same units")
        delta = {k: metrics[k] - prev[k] if metrics.get(k) is not None and
                 prev.get(k) is not None else None for k in metrics.keys() | prev.keys()}
        residual = (metrics["assets"] - metrics["liabilities"] - metrics["equity"]
                    if all(metrics.get(k) is not None for k in ("assets", "liabilities", "equity"))
                    else None)
        result["accounts"].append({"id": r["id"], "source": r["source"],
            "as_of": r["as_of"], "unit": r["unit"], "entity": r["entity"],
            "prior": old["id"] if old else None, "changes": delta, "residual": residual})
        prior[group] = r, metrics

    # One schedule per class, date and unit. Exclude headings and embedded subtotals.
    pools = {}
    for r in rows("schedules"):
        parts = r["parts"]
        require(isinstance(parts, dict) and parts, "schedule needs sections")
        totals = {}
        for label, values in parts.items():
            require(isinstance(values, list) and values, "empty section")
            totals[key(label)] = sum(number(q) for q in values)
        pools[r["id"]] = [v for part in parts.values() for v in part]
        stated = number(r["heading"])
        total = sum(totals.values())
        result["schedules"].append({"id": r["id"], "source": r["source"],
            "rows": sum(map(len, parts.values())), "subtotals": totals,
            "total": total, "total_minus_heading": total - stated,
            "matching_sections": sorted(k for k, n in totals.items() if n == stated)})

    result["overlaps"] = []
    for r in rows("overlaps"):
        left, right = key(r["left"]), key(r["right"])
        require(left != right and left in pools and right in pools, "invalid pool comparison")
        result["overlaps"].append({"id": r["id"], "left": left, "right": right,
            "source": r["source"], **overlap(pools[left], pools[right])})

    result["amount_tests"] = []
    for r in rows("amount_tests"):
        pool = key(r["pool"])
        result["amount_tests"].append({"id": r["id"], "pool": pool, "source": r["source"],
            "target": r["target"], **combinations(pools[pool], r["target"])})

    # Each evidence row describes a distinct lot within a stage. No fuzzy joins.
    lots = defaultdict(lambda: defaultdict(list))
    seen = set()
    for r in rows("holdings"):
        stage = key(r["stage"])
        require(stage in {"record", "issued", "receipt", "reference"}, "unknown stage")
        ident = tuple(key(r[k]) for k in ("action", "holder", "unit", "level"))
        require(ident[-1] in ("aggregate", "registered", "beneficial"), "unknown tier")
        token = (ident[0], stage, ident[2], ident[3], key(r["lot"]))
        require(token not in seen, "duplicate lot within evidence tier")
        seen.add(token)
        day(r["as_of"])
        number(r["units"])
        lots[ident][stage].append(r)
    for ident, stages in sorted(lots.items()):
        ratio = doc["actions"][ident[0]]
        num, den = number(ratio["num"]), number(ratio["den"])
        require(num and den, "ratio must be positive")
        for e in stages.get("record", []):
            require(e["as_of"] == day(ratio["record_date"]), "wrong record date")
        def quantity(stage):
            return sum(e["units"] for e in stages[stage]) if stage in stages else None
        recorded, issued, received = map(quantity, ("record", "issued", "receipt"))
        expected = None
        if recorded is not None:
            expected, fraction = divmod(recorded * num, den)
            require(not fraction, "fractional entitlement needs explicit review")
        ref = quantity("reference")
        def gap(a, b):
            return None if a is None or b is None else a - b
        result["holdings"].append({"key": list(ident), "expected": expected,
            "issued": issued, "receipt_evidence_units": received,
            "issued_minus_expected": gap(issued, expected),
            "receipt_minus_expected": gap(received, expected),
            "issued_minus_reference": gap(issued, ref),
            "evidence": {k: sorted(e["id"] for e in v) for k, v in stages.items()}})
    return result


def compare(before, after):
    require(before["case_id"] == after["case_id"], "different cases")
    a, b = before["source_digests"], after["source_digests"]
    return {"added": sorted(b.keys()-a.keys()), "removed": sorted(a.keys()-b.keys()),
            "revised": sorted(k for k in a.keys() & b.keys() if a[k] != b[k]),
            "snapshot_changed": before["snapshot"] != after["snapshot"],
            "previous_snapshot": before["snapshot"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot")
    parser.add_argument("--previous", help="earlier input snapshot for the same case")
    args = parser.parse_args()
    try:
        report = reconcile(load(args.snapshot))
        if args.previous:
            report["comparison"] = compare(reconcile(load(args.previous)), report)
        print(json.dumps(report, sort_keys=True, indent=2, allow_nan=False))
    except (KeyError, TypeError, ValueError, OSError, AttributeError, RecursionError) as exc:
        print("Input rejected (" + type(exc).__name__ + "). Check schema and sources.",
              file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
