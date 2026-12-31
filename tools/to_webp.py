#!/usr/bin/env python3
"""Convert a screenshot to WebP, targeting roughly 40–120 KB while staying legible."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

MIN_BYTES = 40 * 1024
MAX_BYTES = 120 * 1024


def convert_with_pillow(src: Path, dest: Path) -> bool:
    try:
        from PIL import Image
    except ImportError:
        return False
    image = Image.open(src)
    if image.mode not in {"RGB", "RGBA"}:
        image = image.convert("RGB")
    quality = 82
    dest.parent.mkdir(parents=True, exist_ok=True)
    while True:
        image.save(dest, "WEBP", quality=quality, method=6)
        size = dest.stat().st_size
        if MIN_BYTES <= size <= MAX_BYTES or quality <= 50 or quality >= 95:
            if size > MAX_BYTES and quality > 50:
                quality -= 6
                continue
            if size < MIN_BYTES and quality < 95:
                quality += 6
                continue
            return True
        if size > MAX_BYTES:
            quality -= 6
        else:
            quality += 6
    return True


def convert_with_ffmpeg(src: Path, dest: Path) -> bool:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    quality = 80
    while True:
        subprocess.check_call(
            [
                ffmpeg,
                "-y",
                "-i",
                str(src),
                "-c:v",
                "libwebp",
                "-quality",
                str(quality),
                "-compression_level",
                "6",
                str(dest),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        size = dest.stat().st_size
        if size > MAX_BYTES and quality > 50:
            quality -= 6
            continue
        if size < MIN_BYTES and quality < 95:
            quality += 6
            continue
        return True


def convert_with_cwebp(src: Path, dest: Path) -> bool:
    cwebp = shutil.which("cwebp")
    if not cwebp:
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    quality = 80
    while True:
        subprocess.check_call(
            [cwebp, "-quiet", "-q", str(quality), str(src), "-o", str(dest)]
        )
        size = dest.stat().st_size
        if size > MAX_BYTES and quality > 50:
            quality -= 6
            continue
        if size < MIN_BYTES and quality < 95:
            quality += 6
            continue
        return True


def convert(src: Path, dest: Path) -> None:
    if src.suffix.lower() == ".webp" and src.resolve() != dest.resolve():
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        return
    if convert_with_pillow(src, dest):
        return
    if convert_with_ffmpeg(src, dest):
        return
    if convert_with_cwebp(src, dest):
        return
    raise SystemExit(
        "Need Pillow, ffmpeg, or cwebp to convert screenshots to WebP. "
        "Install one of those, or pass an existing .webp file."
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Convert a screenshot to WebP")
    parser.add_argument("src")
    parser.add_argument("dest")
    args = parser.parse_args()
    convert(Path(args.src), Path(args.dest))
    print(f"{args.dest}: {Path(args.dest).stat().st_size} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
