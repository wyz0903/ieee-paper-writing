#!/usr/bin/env python3
"""Build clean release archives (.skill and .zip) for ieee-paper-writing."""

from __future__ import annotations

import argparse
import hashlib
import zipfile
from pathlib import Path

SKILL_NAME = "ieee-paper-writing"
SKIP_DIRS = {"__pycache__", ".git", ".pytest_cache"}
SKIP_SUFFIXES = {".pyc", ".pyo"}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def iter_skill_files(skill_dir: Path) -> list[Path]:
    files: list[Path] = []
    for path in sorted(skill_dir.rglob("*")):
        if path.is_dir():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.suffix in SKIP_SUFFIXES:
            continue
        files.append(path)
    return files


def build_archive(skill_dir: Path, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for src in iter_skill_files(skill_dir):
            rel = src.relative_to(skill_dir).as_posix()
            arcname = f"{SKILL_NAME}/{rel}"
            info = zipfile.ZipInfo(arcname, date_time=(2026, 12, 21, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, src.read_bytes())


def main() -> None:
    parser = argparse.ArgumentParser(description="Package ieee-paper-writing release archives.")
    parser.add_argument("--version", required=True, help="Semver string without leading v, e.g. 2.0.0")
    parser.add_argument("--out-dir", default="dist", help="Output directory relative to repo root")
    args = parser.parse_args()

    version = args.version.lstrip("v")
    repo_root = Path(__file__).resolve().parent.parent
    skill_dir = repo_root / SKILL_NAME
    if not (skill_dir / "SKILL.md").is_file():
        raise SystemExit(f"Missing SKILL.md under {skill_dir}")

    out_dir = (repo_root / args.out_dir).resolve()
    skill_pkg = out_dir / f"{SKILL_NAME}.skill"
    zip_pkg = out_dir / f"{SKILL_NAME}-{version}.zip"

    build_archive(skill_dir, skill_pkg)
    build_archive(skill_dir, zip_pkg)

    for pkg in (skill_pkg, zip_pkg):
        print(f"{sha256_file(pkg)}  {pkg.name}  ({pkg.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
