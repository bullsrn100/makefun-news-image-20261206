"""Write the 6 December 2026 world-news front page to /output/entry.png.

The entry image is the JPEG held in this repository as entry.jpg. This
program copies it byte-for-byte into the output directory (named entry.png
either way, per the competition rules) using a staging-file write, fsync,
atomic rename and a read-back verification, so two runs write identical
bytes. Standard library only; no network.
"""

import hashlib
import os
import struct
import sys

SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.jpg")
OUTPUT_NAME = "entry.png"
MAX_BYTES = 1048576
MAX_DIMENSION = 1024


def jpeg_dimensions(data: bytes) -> tuple:
    """Return (width, height) from a JPEG's first SOF marker, or (0, 0)."""
    if data[:2] != b"\xff\xd8":
        return (0, 0)
    pos = 2
    while pos + 9 < len(data):
        if data[pos] != 0xFF:
            return (0, 0)
        marker = data[pos + 1]
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        if pos + 4 > len(data):
            return (0, 0)
        length = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            height = struct.unpack(">H", data[pos + 5:pos + 7])[0]
            width = struct.unpack(">H", data[pos + 7:pos + 9])[0]
            return (width, height)
        pos += 2 + length
    return (0, 0)


def main() -> int:
    with open(SOURCE, "rb") as f:
        data = f.read()
    if len(data) == 0:
        print("error: source image is empty", file=sys.stderr)
        return 1
    if len(data) > MAX_BYTES:
        print("error: source image exceeds 1 MiB", file=sys.stderr)
        return 1
    width, height = jpeg_dimensions(data)
    if width == 0 or height == 0:
        print("error: source is not a readable JPEG", file=sys.stderr)
        return 1
    if width > MAX_DIMENSION or height > MAX_DIMENSION:
        print("error: image %dx%d exceeds 1024x1024" % (width, height),
              file=sys.stderr)
        return 1

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    dest = os.path.join(out_dir, OUTPUT_NAME)
    staging = dest + ".tmp"

    # Remove any stale staging file from an interrupted earlier run.
    if os.path.exists(staging):
        os.remove(staging)

    with open(staging, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(staging, dest)
    os.chmod(dest, 0o644)

    with open(dest, "rb") as f:
        written = f.read()
    if len(written) != len(data) or written != data:
        print("error: read-back verification failed", file=sys.stderr)
        return 1

    print("wrote %s (%d bytes, %dx%d, sha256 %s)"
          % (dest, len(written), width, height,
             hashlib.sha256(written).hexdigest()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
