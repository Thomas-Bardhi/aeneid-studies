import argparse
from hashlib import sha256
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("study_dir", type=Path)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    digest = sha256((args.study_dir / "PROTOCOL.md").read_bytes()).hexdigest()
    lock = args.study_dir / "PROTOCOL.sha256"
    try:
        with lock.open("w" if args.force else "x") as file:
            file.write(digest + "\n")
    except FileExistsError:
        parser.error(f"{lock} exists; use --force only during setup")
    print(digest)


if __name__ == "__main__":
    main()
