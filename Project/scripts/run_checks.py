"""Cross-platform runner for lint, typecheck, and test targets."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"


def run_step(cmd: list[str], cwd: Path) -> None:
    print(f"==> ({cwd.name}) {' '.join(cmd)}", flush=True)
    result = subprocess.run(cmd, cwd=cwd)
    if result.returncode != 0:
        sys.exit(result.returncode)


def lint() -> None:
    run_step(["uv", "run", "ruff", "check", "."], BACKEND)
    run_step(["uv", "run", "ruff", "format", "--check", "."], BACKEND)
    run_step(["pnpm", "lint"], FRONTEND)


def typecheck() -> None:
    run_step(["uv", "run", "mypy", "app"], BACKEND)
    run_step(["pnpm", "typecheck"], FRONTEND)


def test() -> None:
    run_step(["uv", "run", "pytest"], BACKEND)
    run_step(["pnpm", "test"], FRONTEND)


def main() -> None:
    if len(sys.argv) != 2 or sys.argv[1] not in {"lint", "typecheck", "test", "check"}:
        print("Usage: python scripts/run_checks.py [lint|typecheck|test|check]", file=sys.stderr)
        sys.exit(2)

    target = sys.argv[1]
    if target == "lint":
        lint()
    elif target == "typecheck":
        typecheck()
    elif target == "test":
        test()
    elif target == "check":
        lint()
        typecheck()
        test()


if __name__ == "__main__":
    main()
