import argparse
import csv
import subprocess
from datetime import datetime, timezone
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("study_dir", type=Path)
    parser.add_argument("--command", required=True)
    parser.add_argument("--primary-metric", required=True)
    parser.add_argument("--nan-count", type=int, required=True)
    parser.add_argument("--dtype-ok", choices=("true", "false"), required=True)
    parser.add_argument("--artifact-path", required=True)
    parser.add_argument("--status", choices=("keep", "discard", "crash"), required=True)
    args = vars(parser.parse_args())
    study = args.pop("study_dir")
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=study, text=True).strip()
    with (study / "results.tsv").open("a", newline="") as file:
        writer = csv.writer(file, delimiter="\t", lineterminator="\n")
        if not file.tell():
            writer.writerow(["timestamp_utc", "commit_sha", *args])
        writer.writerow([datetime.now(timezone.utc).isoformat(), sha, *args.values()])


if __name__ == "__main__":
    main()
