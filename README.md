# Aeneid Lab

## Quickstart (Python 3.11+)

```sh
uv sync
uv run pytest
```

The older Option A suite needs ML dependencies:
`uv run --extra ml pytest studies/option-a-g0/tests`.

## Start a study

Tom or Nate starts from the template. Before looking at data:

```sh
study=studies/my-study
cp -R studies/_template "$study"
# Finalize eval.py and have the driver and reviewer sign PROTOCOL.md.
uv run python "$study/eval.py"
uv run python scripts/lock_protocol.py "$study"
git add "$study"
```

Commit the lock with the study. Use `--force` to refresh it only during
setup. Once merged, leave the protocol, lock and evaluator untouched.
Iterate in `experiment.py` and append each run with `scripts/log_result.py`.

## Queue a GPU run

On basalt, [install gpu-run](scripts/basalt/README.md), then run
`gpu-run uv run python studies/my-study/eval.py` from the repo root.
Jobs wait for exclusive access; logs go to `~/.local/share/aeneid/gpu_runs.tsv`.

## Hostile PR Audit

When ready, send The Experimenter the PR URL and ask:
“Run the Hostile PR Audit on this PR. Check the bootstrap receipt against
the head SHA, review gate edits, and challenge the protocol and results.”
