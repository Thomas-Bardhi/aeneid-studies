import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest


GATE = Path(__file__).resolve().parents[1] / "scripts/bootstrap_gate.py"


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def commit():
    git("add", ".")
    git("commit", "-qm", "fixture")


def lock(study):
    digest = hashlib.sha256((study / "PROTOCOL.md").read_bytes()).hexdigest()
    (study / "PROTOCOL.sha256").write_text(digest + "\n")


@pytest.fixture
def study(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("EMAIL", "fixture@example.invalid")
    git("init", "-q", "-b", "main")
    directory = Path("studies/demo")
    directory.mkdir(parents=True)
    (directory / "PROTOCOL.md").write_text("original\n")
    (directory / "eval.py").write_text("pass\n")
    (directory / "experiment.py").write_text("pass\n")
    return directory


def branch(study, locked=True):
    if locked:
        lock(study)
    commit()
    git("switch", "-qc", "study")


def run(expected, *, tests=False):
    commit()
    command = [sys.executable, str(GATE), "--base-ref", "main"]
    if not tests:
        command.append("--skip-pytest")
    result = subprocess.run(command)
    receipt = json.loads(Path("bootstrap_receipt.json").read_text())
    assert receipt["status"] == expected
    assert result.returncode == (0 if expected == "VERIFIED" else 1)
    assert receipt["commit_sha"] == git("rev-parse", "HEAD")
    return receipt


def test_experiment_only(study):
    branch(study)
    (study / "experiment.py").write_text("print(1)")
    receipt = run("VERIFIED")
    assert receipt["changed_files"] == ["studies/demo/experiment.py"]
    assert not receipt["gate_modified"]


def test_stale_hash_before_merge(study):
    branch(study, locked=False)
    lock(study)
    (study / "PROTOCOL.md").write_bytes(b"original\r\n")
    checks = run("FAILED")["checks"]
    assert not checks["protocol_hash"]["passed"]
    assert checks["post_lock"]["passed"]


def test_setup_is_editable(study):
    branch(study, locked=False)
    (study / "PROTOCOL.md").write_text("updated")
    (study / "eval.py").write_text("print(2)")
    lock(study)
    run("VERIFIED")


@pytest.mark.parametrize("file", ["eval.py", "PROTOCOL.md", "PROTOCOL.sha256"])
def test_locked(study, file):
    branch(study)
    if file == "PROTOCOL.sha256":
        (study / file).unlink()
    else:
        (study / file).write_text("changed")
        lock(study)
    checks = run("FAILED")["checks"]
    assert checks["protocol_hash"]["passed"]
    assert str(study / file) in checks["post_lock"]["details"]


@pytest.mark.parametrize("path", ["holdouts/secret", "../holdouts"])
def test_holdouts(study, path):
    branch(study)
    (study / "experiment.py").write_text(f"p = {path!r}")
    assert not run("FAILED")["checks"]["holdout"]["passed"]


@pytest.mark.parametrize("file", ["scripts/bootstrap_gate.py", ".github/workflows/bootstrap-gate.yml"])
def test_gate_flag(study, file):
    path = Path(file)
    path.parent.mkdir(parents=True)
    path.write_text("original")
    branch(study)
    path.write_text("changed")
    assert run("VERIFIED")["gate_modified"]


@pytest.mark.parametrize("regression", [False, True])
def test_xfail_is_not_a_regression(study, regression):
    branch(study)
    Path("test_sample.py").write_text(
        "import pytest\n@pytest.mark.xfail\ndef test_known(): assert False\n"
        "def test_ok(): pass\n"
        f"def test_change(): assert {not regression}\n"
    )
    summary = run("FAILED" if regression else "VERIFIED", tests=True)["pytest_summary"]
    assert summary["passed"] == 2 - regression
    assert summary["xfailed"] == 1
    assert summary["failed"] == summary["exit_code"] == int(regression)
