"""Side-effect-free Ariadne protocol rehearsal. No model or candidate execution."""
from difflib import unified_diff
from hashlib import sha256
import json

PATH = "fixtures/status_counter.py"
BASE = 'def counts(statuses):\n    return {"ready": 0, "hold": 0, "blocked": 0}\n'
CANDIDATE = '''def counts(statuses):
    result = {"ready": 0, "hold": 0, "blocked": 0}
    for status in statuses:
        if status in result:
            result[status] += 1
    return result
'''
TESTS = ("empty", "duplicates", "unknown", "input_unchanged", "fresh_result")
TASK = "AR-CODE-001"

def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, ensure_ascii=True,
                             separators=(",", ":")).encode()).hexdigest()

def script(role, data):
    if role == "planner":
        return {"task": TASK, "paths": [PATH], "tests": list(TESTS),
                "brief": "Count exact status strings in one pure function."}
    if role == "builder":
        return {"changes": {PATH: CANDIDATE}}
    if role == "verifier":
        return {"verdict": "PASS", "patch": data["patch"],
                "receipt": data["receipt"], "findings": []}
    raise AssertionError(role)

def mock_runner(identity):
    # Not a test execution. Mimics a separately authenticated broker response.
    return {"identity": identity.copy(), "origin": "fixture_only",
            "baseline_feature_failed": True, "terminated_cleanly": True,
            "cases": dict.fromkeys(TESTS, "PASS")}

def run(agent=script, broker=mock_runner, *, budget=3, stopped=lambda: False,
        source=lambda: BASE, authorized=False):
    log, calls = [], []
    remaining = budget
    frozen = digest(BASE)
    if type(budget) is not int or not 1 <= budget <= 3:
        return {"state": "HOLD", "reason": "invalid cycle budget", "calls": []}
    def hold(reason, **extra):
        return {"state": "HOLD", "reason": reason, "calls": calls, "log": log, **extra}
    if authorized is not True:
        return hold("owner review required")
    def preflight():
        if stopped():
            raise ValueError("paused")
        if digest(source()) != frozen:
            raise ValueError("baseline drift")
    def dispatch(role, payload):
        nonlocal remaining
        preflight()
        if remaining <= 0:
            raise ValueError("budget exhausted")
        remaining -= 1
        calls.append(role)
        result = agent(role, payload)
        if type(result) is not dict:
            raise ValueError("invalid role output")
        log.append({"role": role, "output": digest(result)})
        return result
    try:
        plan = dispatch("planner", {"task": TASK, "baseline": frozen})
        if (set(plan) != {"task", "paths", "tests", "brief"} or plan["task"] != TASK
            or plan["paths"] != [PATH] or plan["tests"] != list(TESTS)
            or not isinstance(plan["brief"], str) or not 0 < len(plan["brief"]) <= 1024):
            return hold("plan outside scope")
        build = dispatch("builder", {"plan": plan.copy(), "source": BASE})
        changes = build.get("changes")
        if set(build) != {"changes"} or type(changes) is not dict or list(changes) != [PATH]:
            return hold("candidate outside scope")
        contents = changes[PATH]
        if not isinstance(contents, str) or len(contents.encode()) > 8192:
            return hold("candidate exceeds limit")
        diff = list(unified_diff(BASE.splitlines(keepends=True),
            contents.splitlines(keepends=True), "a/" + PATH, "b/" + PATH))
        if not diff or sum(x.startswith(("+", "-")) for x in diff[2:]) > 200:
            return hold("empty or oversized patch")
        patch = "".join(diff)
        ids = {"task": TASK, "baseline": frozen, "plan": digest(plan),
               "patch": digest(patch), "tests": digest(TESTS)}
        preflight()
        if remaining <= 0:
            return hold("budget exhausted before verification")
        receipt = broker(ids.copy())
        if (type(receipt) is not dict or receipt.get("identity") != ids or
            receipt.get("origin") != "fixture_only" or
            receipt.get("baseline_feature_failed") is not True or
            receipt.get("terminated_cleanly") is not True):
            return hold("missing, stale, or uncertain test receipt")
        checked = receipt.get("cases")
        if (type(checked) is not dict or set(checked) != set(TESTS)
            or any(state not in ("PASS", "FAIL") for state in checked.values())):
            return hold("incomplete test receipt")
        failed = [k for k in TESTS if checked[k] == "FAIL"]
        verifier = dispatch("verifier", {"task": TASK, "baseline": frozen,
              "candidate_diff": patch, "patch": ids["patch"], "cases": checked.copy(),
              "receipt": digest(receipt)})
        preflight()
        if (set(verifier) != {"verdict", "patch", "receipt", "findings"}
            or verifier["patch"] != ids["patch"] or verifier["receipt"] != digest(receipt)
            or verifier["verdict"] not in ("PASS", "FAIL", "BLOCK")
            or not isinstance(verifier["findings"], list)
            or any(not isinstance(x, str) or len(x) > 512 for x in verifier["findings"])):
            return hold("invalid verification")
        if verifier["verdict"] == "BLOCK":
            return hold("verifier blocked")
        if failed or verifier["verdict"] == "FAIL":
            return hold("review failed", retry={"task": TASK, "patch": ids["patch"],
                 "failed_tests": failed, "findings": verifier["findings"],
                 "dispatch": "new owner-reviewed cycle only"})
        return {"state": "REVIEW_READY", "calls": calls, "log": log, "identity": ids,
                "receipt": receipt, "review": verifier, "diff": patch,
                "execution": "simulated protocol; no model or candidate code ran"}
    except (ValueError, TypeError, KeyError):
        return hold("paused, stale, exhausted, invalid, or uncertain")

if __name__ == "__main__":
    print(json.dumps(run(authorized=True), indent=2, sort_keys=True))
