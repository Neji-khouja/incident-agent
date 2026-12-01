"""Fetch the benchmark datasets into data/ (data/ is gitignored)."""

from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    raise SystemExit("TODO: implement dataset download")


if __name__ == "__main__":
    main()
