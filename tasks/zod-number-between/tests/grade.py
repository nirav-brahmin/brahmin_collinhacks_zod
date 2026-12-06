#!/usr/bin/env python3
"""Harbor verifier grader for zod tasks (hackathon reward formula).

Reads the vitest JSON report and computes:
  - any pass_to_pass test not passing (missing counts as failing) -> 0.0
  - else reward = passed fail_to_pass / total fail_to_pass
A test id is "<repo-relative file>::<test full name>". vitest reports each test up to
three times (runtime, compile-mode project, typecheck); a test passes only if every
occurrence passed. Missing tests count as failed.
"""
import json, os, re, sys

REPO = "/app/zod"
OUT = "/logs/verifier"


def norm_name(rel, full):
    # typecheck results prefix the full name with the package-relative file path
    m = re.match(r"^\S+\.test\.tsx? (.*)$", full, re.S)
    if m and rel.endswith(full.split(" ", 1)[0]):
        return m.group(1)
    return full


def load_results(path):
    status, file_failed = {}, set()
    try:
        data = json.load(open(path))
    except Exception as e:  # vitest crashed before writing a report
        return None, None, f"no vitest report: {e}"
    for tr in data.get("testResults", []):
        rel = os.path.relpath(tr["name"], REPO)
        if tr.get("status") != "passed":
            file_failed.add(rel)
        for a in tr.get("assertionResults", []):
            tid = f"{rel}::{norm_name(rel, a['fullName'])}"
            ok = a.get("status") == "passed"
            status[tid] = status.get(tid, True) and ok
    return status, file_failed, None


def main():
    REPORT = sys.argv[1] if len(sys.argv) > 1 else "/logs/verifier/vitest.json"
    TESTS = sys.argv[2] if len(sys.argv) > 2 else "/tests"
    f2p = json.load(open(os.path.join(TESTS, "fail_to_pass.json")))
    p2p = json.load(open(os.path.join(TESTS, "pass_to_pass.json")))
    status, file_failed, err = load_results(REPORT)
    detail = {"error": err}
    if status is None:
        reward = 0.0
    else:
        p2p_fail = [t for t in p2p if not status.get(t, False)]
        f2p_pass = [t for t in f2p if status.get(t, False)]
        detail.update(
            p2p_total=len(p2p), p2p_failed=len(p2p_fail), p2p_failed_sample=p2p_fail[:20],
            f2p_total=len(f2p), f2p_passed=len(f2p_pass),
            f2p_failed=[t for t in f2p if t not in f2p_pass],
        )
        if p2p_fail:  # file-level crashes surface as missing ids, so judging listed ids is enough
            reward = 0.0
        else:
            reward = round(len(f2p_pass) / len(f2p), 4) if f2p else 0.0
    detail["reward"] = reward
    os.makedirs(OUT, exist_ok=True)
    json.dump(detail, open(os.path.join(OUT, "grade.json"), "w"), indent=2)
    open(os.path.join(OUT, "reward.txt"), "w").write(f"{reward}\n")
    print(json.dumps(detail, indent=2))


if __name__ == "__main__":
    main()
