"""The existing Option A suite imports the optional ML stack at collection."""

from importlib.util import find_spec


if find_spec("torch") is None:
    collect_ignore_glob = ["studies/option-a-g0/tests/test_*.py"]
