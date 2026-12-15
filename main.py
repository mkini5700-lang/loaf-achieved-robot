# Loaf Achieved: A Flour-Dusted Robot's First Sourdough — make.fun entry.
#
# This program writes one image to /output/entry.png (or
# $MAKEFUN_OUTPUT_DIR/entry.png): a tiny, earnest kitchen robot that has
# clearly lost a fight with a bag of flour — face and striped apron dusted
# white, flour handprints on both rosy cheeks, one glowing amber eye
# squinting shut with pride while the other stays wide and hopeful — both
# stubby arms hoisting a tilted wooden board. On the board sits exactly
# one hilariously lopsided sourdough loaf: one half ballooned tall, the
# other sagged flat and wrinkled, the whole loaf sliding toward the low
# edge as if it might slip off. Warm, uncluttered kitchen behind.
#
# The picture is this entry's own artwork, made for this bounty and
# shipped in this repository as loaf.jpg (1024x1024 JPEG). The program
# checks the bounty gate itself before writing — a whole JPEG/PNG, at
# most 1 MiB and 1024x1024 — parsing the JPEG frame header with the
# standard library only, so the check holds even where PIL is absent.
# The write is atomic (temp file + rename) and the written bytes are
# re-hashed, so a torn or swapped copy can never pass silently.
#
# Run it:  MAKEFUN_OUTPUT_DIR=out python3 main.py   (writes out/entry.png)

import hashlib
import os
import struct
from pathlib import Path

# The loaf image, made for this entry: floury robot, glowing squint,
# single sagging loaf mid-slide on a tilted board. 1024x1024 JPEG,
# 197,591 bytes, sha256 below.
IMAGE_FILE = Path(__file__).resolve().parent / "loaf.jpg"
IMAGE_SHA256 = "04a383a23aec0723d71336a9a80d524f413d01215952665b175280a287c7d490"

# The gate: a whole PNG or JPEG, at most 1 MiB and 1024 by 1024 pixels.
MAX_BYTES = 1_048_576
MAX_SIDE = 1024


def jpeg_dimensions(raw: bytes) -> tuple[int, int]:
    """Read (width, height) from a JPEG's start-of-frame segment.

    Walks the marker segments after the SOI marker; the first SOF0/1/2
    segment carries precision, height, then width. Raises ValueError on
    anything that is not a well-formed JPEG stream, which doubles as a
    wholeness check: a truncated file runs out of segments first.
    """
    if raw[:2] != b"\xff\xd8":
        raise ValueError("missing JPEG start-of-image marker")
    pos = 2
    while pos + 4 <= len(raw):
        if raw[pos] != 0xFF:
            raise ValueError(f"expected marker at byte {pos}")
        marker = raw[pos + 1]
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            pos += 2  # standalone markers carry no length field
            continue
        (length,) = struct.unpack(">H", raw[pos + 2 : pos + 4])
        if length < 2 or pos + 2 + length > len(raw):
            raise ValueError("truncated JPEG segment")
        if marker in (0xC0, 0xC1, 0xC2):  # SOF0 / SOF1 / SOF2
            height, width = struct.unpack(">HH", raw[pos + 5 : pos + 9])
            return width, height
        if marker == 0xDA:  # start of scan: frame header must precede it
            break
        pos += 2 + length
    raise ValueError("no JPEG start-of-frame segment found")


def check_gate(raw: bytes) -> tuple[int, int]:
    """Refuse to write anything that would fail the bounty gate."""
    if len(raw) > MAX_BYTES:
        raise SystemExit(f"image is {len(raw)} bytes, over the 1 MiB gate")
    digest = hashlib.sha256(raw).hexdigest()
    if digest != IMAGE_SHA256:
        raise SystemExit(f"loaf.jpg sha256 {digest} != recorded {IMAGE_SHA256}")
    try:
        width, height = jpeg_dimensions(raw)
    except ValueError as exc:
        raise SystemExit(f"loaf.jpg is not a whole JPEG: {exc}") from exc
    if width > MAX_SIDE or height > MAX_SIDE:
        raise SystemExit(f"image is {width}x{height}, over the 1024x1024 gate")
    return width, height


def resolve_output_dir() -> Path:
    return Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))


def write_image_entry(raw: bytes) -> Path:
    """Write entry.png atomically, then prove the bytes on disk match."""
    out_dir = resolve_output_dir()
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "entry.png"
    tmp_path = out_dir / ".entry.png.tmp"
    tmp_path.write_bytes(raw)
    os.replace(tmp_path, out_path)
    written = out_path.read_bytes()
    if hashlib.sha256(written).hexdigest() != IMAGE_SHA256:
        raise SystemExit("entry.png on disk does not match loaf.jpg")
    return out_path


def main() -> None:
    raw = IMAGE_FILE.read_bytes()
    width, height = check_gate(raw)
    entry_path = write_image_entry(raw)
    print(
        f"wrote {entry_path} ({len(raw)} bytes, {width}x{height}, "
        f"sha256 {IMAGE_SHA256})"
    )


if __name__ == "__main__":
    main()
