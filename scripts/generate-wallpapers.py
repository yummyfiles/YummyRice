#!/usr/bin/env python3
import argparse
import hashlib
import json
import math
import pathlib
import struct
import tempfile
import zlib


def color(value, fallback):
    value = value if isinstance(value, str) else fallback
    value = value.removeprefix("#")
    if len(value) != 6:
        value = fallback.removeprefix("#")
    return tuple(int(value[index:index + 2], 16) for index in (0, 2, 4))


def blend(first, second, amount):
    return tuple(round(a + (b - a) * amount) for a, b in zip(first, second))


def chunk(kind, data):
    return (
        struct.pack(">I", len(data))
        + kind
        + data
        + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    )


def render_png(theme, palette, width, height):
    background = color(palette.get("bg"), "#08090c")
    surface = color(palette.get("bg2"), "#12141a")
    accent = color(palette.get("accent"), "#8080ff")
    accent2 = color(palette.get("accent2"), "#b0b0ff")
    seed = int.from_bytes(hashlib.sha256(theme.encode("utf-8")).digest()[:4], "big")
    center_x = 0.55 + (seed % 31) / 100
    center_y = 0.3 + ((seed >> 8) % 35) / 100
    phase = (seed >> 16) % 360
    radius_scale = 1.15
    raw = bytearray()

    for y in range(height):
        fy = y / max(1, height - 1)
        raw.append(0)
        for x in range(width):
            fx = x / max(1, width - 1)
            base = blend(background, surface, min(0.34, 0.1 + fy * 0.22 + fx * 0.06))
            dx = (fx - center_x) * 1.1
            dy = fy - center_y
            radius = math.sqrt(dx * dx + dy * dy)
            glow = max(0.0, 1.0 - radius * radius_scale) ** 2
            angle = math.degrees(math.atan2(dy, dx)) + phase
            ring = max(0.0, 1.0 - abs((radius * 7.0) % 1.0 - 0.5) * 7.0)
            line = 1.0 if int((x + y + phase * 3) / 180) % 2 == 0 and (x + y + phase) % 180 < 2 else 0.0
            detail = max(0.0, glow * 0.18 + ring * glow * 0.035 + line * 0.035)
            ink = accent2 if int(angle // 45) % 2 else accent
            raw.extend(blend(base, ink, min(0.28, detail)))

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(raw, 8)) + chunk(b"IEND", b"")


def generate_wallpaper(theme, manifest, output, width=1280, height=720, force=False):
    if output.exists() and not force:
        return False
    data = json.loads(manifest.read_text(encoding="utf-8"))
    palette = data.get("palette", {})
    image = render_png(theme, palette, width, height)
    output.parent.mkdir(parents=True, exist_ok=True)
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(dir=output.parent, prefix=".wallpaper-", delete=False) as handle:
            handle.write(image)
            temp_path = pathlib.Path(handle.name)
        temp_path.replace(output)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
    return True


def main():
    parser = argparse.ArgumentParser(description="Generate original palette-based YummyRice wallpapers.")
    parser.add_argument("--rice-root", type=pathlib.Path, default=pathlib.Path.home() / ".config/rices")
    parser.add_argument("--theme-root", type=pathlib.Path, default=pathlib.Path.home() / ".config/yummyfiles/themes")
    parser.add_argument("--theme", action="append", dest="themes")
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if args.width < 1 or args.height < 1:
        parser.error("image dimensions must be positive")

    themes = args.themes or sorted(
        path.name for path in args.theme_root.iterdir()
        if path.is_dir() and (path / "theme.json").is_file()
    )
    for theme in themes:
        manifest = args.theme_root / theme / "theme.json"
        if not manifest.is_file():
            parser.error(f"missing palette manifest for {theme}: {manifest}")
        output = args.rice_root / theme / "wallpaper/wallpaper.png"
        if generate_wallpaper(theme, manifest, output, args.width, args.height, args.force):
            print(f"generated {theme}")
        else:
            print(f"preserved {theme} wallpaper")


if __name__ == "__main__":
    main()
