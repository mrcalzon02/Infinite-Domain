"""Paint the Darknet Anchor panels and Datavore circuitry from original pixel motifs."""

from pathlib import Path
import struct
import zlib


ROOT = Path(__file__).resolve().parents[2]
ANCHOR = ROOT / "kubejs/assets/ae2/textures/block"
DATAVORE = ROOT / (
    "dev/packdev/darknet-worldgen-patch/src/main/resources/"
    "assets/infinite_domain/textures/entity/datavore_circuitry.png"
)

ANCHOR_PALETTE = {
    ".": (22, 18, 26, 255),
    "#": (48, 45, 56, 255),
    "+": (78, 69, 83, 255),
    "b": (111, 92, 105, 255),
    "t": (58, 30, 45, 255),
    "c": (135, 33, 57, 255),
}
SIGNAL = ((53, 28, 41, 255), (192, 40, 68, 255), (254, 98, 119, 255))
ACTIVE = ((36, 22, 38, 255), (202, 59, 107, 255), (255, 160, 205, 255))

ANCHOR_PANELS = {
    "front": (
        "################",
        "#+b++++++++++b+#",
        "#+.tttttttttt.+#",
        "#+.t........t.+#",
        "#+.t..c..c..t.+#",
        "#+.t.cs..sc.t.+#",
        "#+.tcs.aa.sct.+#",
        "#+.ts.a..a.st.+#",
        "#+.ts.a..a.st.+#",
        "#+.tcs.aa.sct.+#",
        "#+.t.cs..sc.t.+#",
        "#+.t..c..c..t.+#",
        "#+.t........t.+#",
        "#+.tttttttttt.+#",
        "#+b++++++++++b+#",
        "################",
    ),
    "side": (
        "################",
        "#+b++++++++++b+#",
        "#+.ttt....ttt.+#",
        "#+.t..a..a..t.+#",
        "#+...cs..sc...+#",
        "#+..css..ssc..+#",
        "#+.css....ssc.+#",
        "#+.ss......ss.+#",
        "#+.css....ssc.+#",
        "#+..css..ssc..+#",
        "#+...cs..sc...+#",
        "#+.t..a..a..t.+#",
        "#+.ttt....ttt.+#",
        "#+............+#",
        "#+b++++++++++b+#",
        "################",
    ),
    "top": (
        "################",
        "#+b++++++++++b+#",
        "#+............+#",
        "#+.cttttttttc.+#",
        "#+.t.s....s.t.+#",
        "#+.t.s....s.t.+#",
        "#+.t..s..s..t.+#",
        "#+.t...aa...t.+#",
        "#+.t...aa...t.+#",
        "#+.t..s..s..t.+#",
        "#+.t.s....s.t.+#",
        "#+.t.s....s.t.+#",
        "#+.cttttttttc.+#",
        "#+............+#",
        "#+b++++++++++b+#",
        "################",
    ),
}


def png_chunk(kind, contents):
    return struct.pack(">I", len(contents)) + kind + contents + struct.pack(">I", zlib.crc32(kind + contents))


def write_png(path, width, height, pixels):
    stride = width * 4
    assert len(pixels) == stride * height
    scanlines = b"".join(b"\0" + pixels[start:start + stride] for start in range(0, len(pixels), stride))
    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", header)
                     + png_chunk(b"IDAT", zlib.compress(scanlines, 9)) + png_chunk(b"IEND", b""))


def paint_panel(panel, frame):
    assert len(panel) == 16 and all(len(row) == 16 for row in panel)
    palette = ANCHOR_PALETTE | {"s": SIGNAL[frame], "a": ACTIVE[frame]}
    return bytes(channel for row in panel for glyph in row for channel in palette[glyph])


def datavore_circuitry():
    size = 128
    pixels = bytearray(size * size * 4)

    def pixel(x, y, color):
        start = (((y % size) * size) + (x % size)) * 4
        pixels[start:start + 4] = bytes(color)

    # Branching violet traces and pale nodes read on body, head, and wing UVs.
    for row in range(4, size, 16):
        for col in range(4, size, 16):
            x = col + 3 * ((row // 16) % 4)
            y = row + 2 * ((col // 16) % 4)
            pink = (210, 54, 231, 168)
            purple = (108, 43, 195, 146)
            for offset in range(7):
                pixel(x + offset, y, pink)
                pixel(x + 6, y + offset, purple)
            for offset in range(1, 4):
                pixel(x + 6 + offset, y + 6, purple)
            pixel(x, y, (232, 171, 255, 220))
            pixel(x + 9, y + 6, (117, 214, 255, 214))
    write_png(DATAVORE, size, size, pixels)


def main():
    for face, panel in ANCHOR_PANELS.items():
        write_png(ANCHOR / f"spatial_anchor_{face}.png", 16, 16, paint_panel(panel, 0))
        write_png(ANCHOR / f"spatial_anchor_{face}_on.png", 16, 32, paint_panel(panel, 1) + paint_panel(panel, 2))
    datavore_circuitry()


if __name__ == "__main__":
    main()
