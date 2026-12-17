import pathlib
import struct
import subprocess
import sys
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
GENERATOR = ROOT / "scripts/generate-wallpapers.py"


class WallpaperGeneratorTests(unittest.TestCase):
    def test_generates_portable_png_and_preserves_existing_wallpaper(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = pathlib.Path(temp_dir)
            palette_dir = root / "palettes/blackglass"
            palette_dir.mkdir(parents=True)
            (palette_dir / "theme.json").write_text(
                '{"palette":{"bg":"#050607","bg2":"#101214","accent":"#ffffff","accent2":"#cccccc"}}',
                encoding="utf-8",
            )
            command = [
                sys.executable,
                str(GENERATOR),
                "--rice-root",
                str(root / "rices"),
                "--theme-root",
                str(root / "palettes"),
                "--width",
                "48",
                "--height",
                "27",
            ]
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)

            wallpaper = root / "rices/blackglass/wallpaper/wallpaper.png"
            content = wallpaper.read_bytes()
            self.assertTrue(content.startswith(b"\x89PNG\r\n\x1a\n"))
            self.assertEqual(struct.unpack(">II", content[16:24]), (48, 27))

            wallpaper.write_bytes(b"user wallpaper")
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(wallpaper.read_bytes(), b"user wallpaper")


if __name__ == "__main__":
    unittest.main()
