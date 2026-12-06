#!/usr/bin/env python3
"""One Egg, One Legendary Breakfast — entry program.

The dish: a single soft egg crowning a bowl of crispy garlic fried
rice, its runny yolk spilling over chili oil, spring onions and toasted
sesame. One egg, stretched by plain pantry ingredients into a generous,
memorable breakfast.

The program ships the finished photograph as dish.jpg (a 1024x683
JPEG, 152,909 bytes) and writes it, byte for byte, to
/output/entry.png, the path the bounty gate reads. It then verifies
the output is a whole JPEG inside the gate's caps (at most 1 MiB and
1024 by 1024 pixels) by parsing the JPEG header itself, using only
the standard library, so the run is deterministic: the same input
bytes always produce the same output bytes.
"""

import hashlib
import os
import shutil
import struct
import sys

# Gate caps from the bounty RULES.txt: at most 1 MiB, at most 1024x1024.
MAX_BYTES = 1_048_576
MAX_SIDE = 1024

SOURCE_NAME = "dish.jpg"
OUTPUT_PATH = "/output/entry.png"


def jpeg_dimensions(path):
    """Return (width, height) of a JPEG by reading its SOF marker.

    Walks the JPEG marker segments until the Start Of Frame marker
    (0xC0-0xCF except 0xC4, 0xC8, 0xCC) that carries the dimensions.
    Raises ValueError if the file is not a JPEG or has no SOF marker.
    """
    with open(path, "rb") as handle:
        head = handle.read(2)
        if head != b"\xff\xd8":
            raise ValueError("not a JPEG: missing SOI marker")
        while True:
            # Markers are 0xFF followed by a non-zero, non-0xFF byte;
            # padding 0xFF bytes and fill bytes are skipped.
            byte = handle.read(1)
            while byte == b"\xff":
                byte = handle.read(1)
            if not byte:
                raise ValueError("not a JPEG: no SOF marker found")
            marker = byte[0]
            if marker == 0xD8:  # SOI, no length field
                continue
            if marker == 0xD9:  # EOI: image ended without a frame
                raise ValueError("not a JPEG: no SOF marker found")
            if 0xD0 <= marker <= 0xD7 or marker == 0x01:
                continue  # standalone markers carry no length
            length_bytes = handle.read(2)
            if len(length_bytes) != 2:
                raise ValueError("truncated JPEG segment")
            (length,) = struct.unpack(">H", length_bytes)
            if length < 2:
                raise ValueError("bad JPEG segment length")
            if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                frame = handle.read(5)
                if len(frame) != 5:
                    raise ValueError("truncated JPEG frame header")
                height, width = struct.unpack(">xHH", frame)
                return width, height
            handle.seek(length - 2, os.SEEK_CUR)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, SOURCE_NAME)

    with open(source, "rb") as handle:
        digest = hashlib.sha256(handle.read()).hexdigest()
    size = os.path.getsize(source)
    width, height = jpeg_dimensions(source)
    if size > MAX_BYTES:
        raise SystemExit(f"dish image {size} bytes exceeds {MAX_BYTES}")
    if width > MAX_SIDE or height > MAX_SIDE:
        raise SystemExit(f"dish image {width}x{height} exceeds {MAX_SIDE}x{MAX_SIDE}")

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    shutil.copyfile(source, OUTPUT_PATH)

    # Verify the bytes that landed are exactly the bytes shipped, and
    # that the output itself parses as a JPEG inside the gate's caps.
    with open(OUTPUT_PATH, "rb") as handle:
        out_digest = hashlib.sha256(handle.read()).hexdigest()
    if out_digest != digest:
        raise SystemExit("output bytes differ from the shipped dish image")
    out_size = os.path.getsize(OUTPUT_PATH)
    out_width, out_height = jpeg_dimensions(OUTPUT_PATH)
    if out_size > MAX_BYTES or out_width > MAX_SIDE or out_height > MAX_SIDE:
        raise SystemExit(
            f"output {out_width}x{out_height}, {out_size} bytes, "
            "fails the gate caps")

    print(f"wrote {OUTPUT_PATH}: {width}x{height} JPEG, "
          f"{size} bytes, sha256 {digest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
