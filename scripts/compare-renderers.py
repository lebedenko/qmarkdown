"""Compare 46b54c2 and candidate CTest builds, isolating each Qt Test data row."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess


def inventory(directory):
    data = subprocess.check_output(["ctest", "--test-dir", directory, "--show-only=json-v1"])
    cases = {}
    for test in json.loads(data)["tests"]:
        props = {prop["name"]: prop["value"] for prop in test["properties"]}
        env = os.environ.copy()
        env.update(entry.split("=", 1) for entry in props.get("ENVIRONMENT", []))
        cwd = props["WORKING_DIRECTORY"]
        name = test["name"]
        command = test["command"]
        # The Qt 6.8 grouped-property revision check relies on the QML
        # registration order established by preceding import cases.
        if name == "qmarkdown-import" or len(command) > 1:
            # Keep the CommonMark probes and explicitly selected Qt slots intact.
            cases[name] = (command, env, cwd)
            continue
        rows = subprocess.check_output(command + ["-datatags"], cwd=cwd, env=env, text=True)
        if not rows.strip():
            raise ValueError(f"Empty Qt Test inventory for {name}")
        for row in rows.splitlines():
            _, slot, *tag = row.split(" ", 2)
            selector = ":".join([slot, *tag])
            key = f"{name}/{selector}"
            if key in cases:
                raise ValueError(f"Duplicate test {key}")
            cases[key] = (command + [selector], env, cwd)
    if not cases:
        raise ValueError(f"No tests in {directory}")
    return cases


def run_case(case):
    command, env, cwd = case
    try:
        result = subprocess.run(command, cwd=cwd, env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, timeout=180)
    except subprocess.TimeoutExpired:
        return "timeout"
    output = result.stdout.decode(errors="replace")
    if result.returncode:
        return f"exit {result.returncode}\n{output}"
    if "SKIP " in output:
        return f"skipped\n{output}"
    return "pass"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path, help="build of commit 46b54c2")
    parser.add_argument("candidate", type=Path)
    parser.add_argument("-j", type=int, default=4)
    args = parser.parse_args()
    baseline = inventory(args.reference)
    candidate = inventory(args.candidate)
    report = {}
    for name in sorted(baseline.keys() | candidate.keys()):
        report[name] = {"reference": "pending" if name in baseline else "new",
                        "candidate": "pending" if name in candidate else "missing"}
    path = args.candidate / "renderer-comparison.json"
    path.write_text(json.dumps(report, indent=2))
    with ThreadPoolExecutor(args.j) as pool:
        for label, cases in [("reference", baseline), ("candidate", candidate)]:
            for name, outcome in zip(cases, pool.map(run_case, cases.values())):
                report[name][label] = outcome
            passed = sum(report[name][label] == "pass" for name in cases)
            print(f"{label} passed {passed}/{len(cases)}", flush=True)
            path.write_text(json.dumps(report, indent=2))
    print(path)
    return int(any(row["reference"] not in ("pass", "new") or row["candidate"] != "pass"
                   for row in report.values()))


if __name__ == "__main__":
    raise SystemExit(main())
