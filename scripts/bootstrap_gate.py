"""Phase 0 checks for a clean checkout of the PR head."""

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path


GATE_FILES = {"scripts/bootstrap_gate.py", ".github/workflows/bootstrap-gate.yml"}
LOCK = "PROTOCOL.sha256"


def git(*args):
    return subprocess.check_output(["git", *args]).decode("utf-8", "surrogateescape")


def paths(*args):
    return git(*args).split("\0")[:-1]


def run_tests():
    result = subprocess.run(
        ["uv", "run", "pytest", "-q"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, errors="replace",
    )
    print(result.stdout, end="")
    last = result.stdout.rstrip().rpartition("\n")[2]
    counts = {"passed": 0, "failed": 0, "xfailed": 0, "errors": 0}
    for count, kind in re.findall(r"(\d+) (passed|failed|xfailed|errors?)\b", last):
        counts["errors" if kind == "error" else kind] = int(count)
    return {"exit_code": result.returncode, **counts}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-ref", default="origin/main")
    parser.add_argument("--output", type=Path, default=Path("bootstrap_receipt.json"))
    parser.add_argument("--skip-pytest", action="store_true")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("receipt already exists; choose a fresh --output")

    checks = {}
    receipt = {
        "gate_version": 1, "commit_sha": None, "base_ref": args.base_ref,
        "status": "FAILED", "checks": checks, "changed_files": [],
        "gate_modified": False, "pytest_summary": None,
    }

    def check(name, errors):
        checks[name] = {"passed": not errors, "details": errors}

    try:
        receipt["commit_sha"] = git("rev-parse", "HEAD").strip()
        changed = paths("diff", "--name-only", "--no-renames", "-z", f"{args.base_ref}...HEAD")
        receipt["changed_files"] = changed
        receipt["gate_modified"] = bool(GATE_FILES.intersection(changed))
        if receipt["gate_modified"]:
            print("WARNING: gate modified; review gate and workflow changes.")

        protected = set()
        for name in paths("ls-tree", "-rz", "--name-only", args.base_ref, "--", "studies"):
            if re.fullmatch(r"studies/[^/]+/PROTOCOL\.sha256", name):
                for target in ("PROTOCOL.md", LOCK, "eval.py"):
                    protected.add(str(Path(name).with_name(target)))
        check("post_lock", sorted(protected.intersection(changed)))

        mismatches = []
        for lock in sorted(Path("studies").glob(f"*/{LOCK}")):
            protocol = lock.with_name("PROTOCOL.md")
            if (not protocol.is_file() or protocol.is_symlink() or lock.is_symlink()
                    or not lock.is_file() or lock.read_bytes().strip()
                    != hashlib.sha256(protocol.read_bytes()).hexdigest().encode()):
                mismatches.append(str(lock))
        check("protocol_hash", mismatches)

        leaks = []
        for name in changed:
            path = Path(name)
            if not (name.startswith("studies/") and name.endswith(".py") and path.exists()):
                continue
            for i, line in enumerate(path.read_bytes().splitlines(), 1):
                if b"holdouts/" in line or b"../holdouts" in line:
                    leaks.append(f"{name}:{i}")
        check("holdout", leaks)

        if not args.skip_pytest:
            summary = receipt["pytest_summary"] = run_tests()
            check("pytest", [] if summary["exit_code"] == 0 else [summary])
        if all(c["passed"] for c in checks.values()):
            receipt["status"] = "VERIFIED"
    except (OSError, subprocess.CalledProcessError) as exc:
        check("execution", [str(exc)])

    with args.output.open("x") as file:
        json.dump(receipt, file, indent=2)
        file.write("\n")
    print(receipt["status"], args.output)
    return int(receipt["status"] != "VERIFIED")


if __name__ == "__main__":
    sys.exit(main())
