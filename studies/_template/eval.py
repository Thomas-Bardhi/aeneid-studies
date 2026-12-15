import hashlib
import json
import math
import random
import subprocess
from pathlib import Path

from experiment import predict


def lock_seed(seed, torch=None):
    random.seed(seed)
    if torch is not None:
        torch.manual_seed(seed)
        torch.use_deterministic_algorithms(True)


def dtype_ok(tensor):
    return str(tensor.dtype).removeprefix("torch.") in {"bfloat16", "float16"}


def nonfinite_counts(tensor):
    return {"nan_count": int(tensor.isnan().sum()), "inf_count": int(tensor.isinf().sum())}


def audit(dataset, seeds, metrics):
    sha = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=Path(__file__).parent, text=True
    ).strip()
    print(json.dumps({
        "git_sha": sha,
        "dataset_hash": hashlib.sha256(dataset).hexdigest(),
        "seeds": seeds,
        "metrics": metrics,
    }, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    seed = 42
    lock_seed(seed)
    data = [(1, 2), (2, 4), (3, 6)]
    errors = [abs(predict(x) - y) for x, y in data]
    audit(json.dumps(data).encode(), [seed], {"mae": math.fsum(errors) / len(data)})
