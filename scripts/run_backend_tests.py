from __future__ import annotations

import importlib.util
import inspect
import pathlib
import sys
import traceback


ROOT = pathlib.Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
TESTS = BACKEND / "tests"

sys.path.insert(0, str(BACKEND))


def load_module(path: pathlib.Path):
    module_name = f"local_{path.stem}"
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> int:
    total = 0
    failures: list[str] = []
    for test_file in sorted(TESTS.glob("test_*.py")):
        module = load_module(test_file)
        for name, func in inspect.getmembers(module, inspect.isfunction):
            if not name.startswith("test_"):
                continue
            total += 1
            try:
                func()
            except Exception:
                failures.append(f"{test_file.name}::{name}\n{traceback.format_exc()}")
    if failures:
        print(f"{len(failures)} of {total} backend tests failed")
        for failure in failures:
            print(failure)
        return 1
    print(f"{total} backend tests passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
