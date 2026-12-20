#!/usr/bin/env python3
"""Download the CASAS labelled smart-home logs (Zenodo 17180309) and extract the Aruba and Milan files.

The archive is checked against its MD5 before anything is extracted. Only the two log files are
written, to data/raw/casas/. Existing files are kept unless --force is given.

Usage:  python scripts/download_casas.py [--force]
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

import requests

URL = "https://zenodo.org/api/records/17180309/files/new_labeled_data.zip/content"
ARCHIVE_MD5 = "86954063e1d2099d288f59227b19a749"
WANTED = ("aruba.txt", "milan.txt")
DEST = Path(__file__).resolve().parents[1] / "data" / "raw" / "casas"


def download(url: str, target: Path) -> str:
    """Stream the archive to target and return its MD5 hex digest."""
    digest = hashlib.md5()
    with requests.get(url, stream=True, timeout=120) as resp:
        resp.raise_for_status()
        with target.open("wb") as fh:
            for chunk in resp.iter_content(chunk_size=1 << 20):
                fh.write(chunk)
                digest.update(chunk)
    return digest.hexdigest()


def extract_wanted(archive: Path, dest: Path, force: bool) -> list[Path]:
    """Copy the wanted files out of the archive, matched by base name only."""
    written: list[Path] = []
    with zipfile.ZipFile(archive) as zf:
        for member in zf.infolist():
            if member.is_dir():
                continue
            name = Path(member.filename).name
            if name not in WANTED:
                continue
            out = dest / name
            if out.exists() and not force:
                print(f"keeping existing {out}")
                continue
            with zf.open(member) as src, out.open("wb") as dst:
                shutil.copyfileobj(src, dst)
            written.append(out)
    return written


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--force", action="store_true", help="overwrite existing files")
    args = ap.parse_args(argv)

    DEST.mkdir(parents=True, exist_ok=True)
    if all((DEST / name).exists() for name in WANTED) and not args.force:
        print("all files present; use --force to re-download")
        return 0

    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "archive.zip"
        print(f"downloading {URL}")
        md5 = download(URL, archive)
        if md5 != ARCHIVE_MD5:
            print(f"MD5 mismatch: got {md5}, expected {ARCHIVE_MD5}; nothing extracted", file=sys.stderr)
            return 1
        if not zipfile.is_zipfile(archive):
            print("downloaded file is not a zip archive", file=sys.stderr)
            return 1
        written = extract_wanted(archive, DEST, args.force)
    for path in written:
        print(f"wrote {path}")
    missing = [n for n in WANTED if not (DEST / n).exists()]
    if missing:
        print(f"archive did not contain: {', '.join(missing)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
