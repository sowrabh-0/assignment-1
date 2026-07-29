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


def normalized_source_bytes(content: bytes) -> bytes:
    text = content.decode("utf-8")
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    return normalized.encode("utf-8")


def normalized_source(source: Path) -> bytes:
    return normalized_source_bytes(source.read_bytes())


def archive_info() -> ZipInfo:
    info = ZipInfo("handler.py")
    info.create_system = 0
    info.date_time = (2020, 1, 1, 0, 0, 0)
    info.compress_type = ZIP_DEFLATED
    info.external_attr = 0o644 << 16
    return info


def package(output_name: str, source: Path) -> None:
    if not source.is_file():
        raise FileNotFoundError(source)

    output = BUILD_DIR / output_name

    with ZipFile(output, "w") as archive:
        archive.writestr(archive_info(), normalized_source(source))

    print(f"Created {output.relative_to(ROOT)}")


def main() -> None:
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    for output_name, source in PACKAGES.items():
        package(output_name, source)


if __name__ == "__main__":
    main()
