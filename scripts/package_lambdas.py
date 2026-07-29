"""Create deterministic Lambda ZIP files required by Terraform."""

from __future__ import annotations

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
BUILD_DIR = ROOT / "terraform" / "build"

PACKAGES = {
    "query-lambda.zip": ROOT / "app" / "lambdas" / "query" / "handler.py",
    "ingestion-lambda.zip": ROOT / "app" / "lambdas" / "ingestion" / "handler.py",
}


def package(output_name: str, source: Path) -> None:
    if not source.is_file():
        raise FileNotFoundError(source)

    output = BUILD_DIR / output_name
    info = ZipInfo("handler.py")
    info.date_time = (2020, 1, 1, 0, 0, 0)
    info.compress_type = ZIP_DEFLATED
    info.external_attr = 0o644 << 16

    with ZipFile(output, "w") as archive:
        archive.writestr(info, source.read_bytes())

    print(f"Created {output.relative_to(ROOT)}")


def main() -> None:
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    for output_name, source in PACKAGES.items():
        package(output_name, source)


if __name__ == "__main__":
    main()
