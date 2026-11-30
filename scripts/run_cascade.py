"""Runs the test cascade level by level and stops at the first level that fails (tests/README.md)

Usage: python scripts/run_cascade.py              (every level)
       python scripts/run_cascade.py --level api  (only one level)
"""
import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

LEVELS = [
    ("unit", "1 · Unitarios", "tests/backend/unit"),
    ("environment", "2 · Entorno local", "tests/environment"),
    ("database", "3 · Base de datos", "tests/backend/database"),
    ("storage", "4 · Fotos en S3", "tests/backend/storage"),
    ("api", "5 · API / JSON", "tests/backend/api"),
    ("ui", "6 · Pantallas", "tests/browser/ui"),
    ("flows", "7 · Flujos y conteo", "tests/browser/flows"),
]


class Cascade:
    def __init__(self, only_level: str = ""):
        self.levels = [level for level in LEVELS if not only_level or level[0] == only_level]
        self.results: list[tuple[str, str, float]] = []

    def run(self) -> bool:
        for key, title, path in self.levels:
            print(f"\n=== {title} ===", flush=True)
            started = time.monotonic()
            passed = subprocess.run([sys.executable, "-m", "pytest", path, "-q", "-rs"], cwd=ROOT).returncode == 0
            self.results.append((title, "✅" if passed else "❌", time.monotonic() - started))
            if not passed:
                break
        self.print_summary()
        return all(state == "✅" for _, state, _ in self.results) and len(self.results) == len(self.levels)

    def print_summary(self) -> None:
        print("\n=== Resumen ===")
        for title, state, seconds in self.results:
            print(f"{state} {title} ({seconds:.0f} s)")
        for _, title, _ in self.levels[len(self.results):]:
            print(f"⏭️ {title} (no corrió: falló un nivel anterior)")


def main() -> None:
    # Windows consoles default to cp1252, which cannot print the ✅ and ❌ marks of the summary
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Corre la cascada de tests")
    parser.add_argument("--level", choices=[key for key, _, _ in LEVELS], default="")
    sys.exit(0 if Cascade(parser.parse_args().level).run() else 1)


if __name__ == "__main__":
    main()
