import importlib.util
import io
import json
import os
import pathlib
import subprocess
import tempfile
import unittest
from unittest import mock
import urllib.error
import urllib.request


ROOT = pathlib.Path(__file__).resolve().parents[1]
HUB_PATH = ROOT / "scripts/wallpaper-hub.py"
GENERATOR = ROOT / "scripts/theme-generate"


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


HUB = load_module(HUB_PATH, "wallpaper_hub")
GENERATOR_SOURCE = ROOT / "scripts/generate-wallpapers.py"
WALLPAPER_GENERATOR = load_module(GENERATOR_SOURCE, "wallpaper_generator")
PNG = WALLPAPER_GENERATOR.render_png(
    "test", {"bg": "#101010", "bg2": "#202020", "accent": "#ffffff", "accent2": "#aaaaaa"}, 24, 16
)


class WallpaperHubTests(unittest.TestCase):
    def metadata(self, **overrides):
        entry = {
            "id": "test-wallpaper",
            "name": "Test wallpaper",
            "creator": "",
            "source_url": "",
            "license_name": "Unknown",
            "license_url": "",
            "redistribution_status": "unknown",
            "theme": "",
            "local_file": "",
        }
        entry.update(overrides)
        return entry

    def test_metadata_accepts_known_statuses_and_rejects_unknown_classification(self):
        for status in HUB.VALID_STATUSES:
            entry = self.metadata(redistribution_status=status)
            if status == "redistributable":
                entry["license_name"] = "Example permissive license"
            self.assertIs(HUB.validate_metadata(entry), entry)
        with self.assertRaisesRegex(HUB.WallpaperError, "status"):
            HUB.validate_metadata(self.metadata(redistribution_status="free"))
        with self.assertRaisesRegex(HUB.WallpaperError, "license_url"):
            HUB.validate_metadata(self.metadata(license_url="file:///tmp/license"))
        with self.assertRaisesRegex(HUB.WallpaperError, "named"):
            HUB.validate_metadata(self.metadata(redistribution_status="redistributable"))

    def test_generated_theme_defaults_are_unknown_until_license_is_provided(self):
        with tempfile.TemporaryDirectory() as temporary:
            rice_root = pathlib.Path(temporary)
            theme = rice_root / "blackglass"
            (theme / "hypr").mkdir(parents=True)
            (theme / "hypr/hyprland.lua").write_text("", encoding="utf-8")
            wallpaper = theme / "wallpaper/wallpaper.png"
            wallpaper.parent.mkdir()
            wallpaper.write_bytes(PNG)
            entries = HUB.list_wallpapers(
                {"version": 1, "assignments": {}, "favorites": [], "entries": []},
                rice_root,
            )
            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0]["redistribution_status"], "unknown")
            self.assertEqual(entries[0]["license_name"], "Unknown")
            self.assertEqual(entries[0]["local_file"], str(wallpaper))
            self.assertEqual(entries[0]["source_url"], "")

    def test_local_import_favorite_assignment_and_remove_keep_original_file(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            theme_root = root / "rices"
            profile = theme_root / "blackglass/hypr/hyprland.lua"
            profile.parent.mkdir(parents=True)
            profile.write_text("", encoding="utf-8")
            original = root / "personal wallpaper.png"
            original.write_bytes(PNG)
            state_path = root / "wallpaper-hub.json"

            entry = HUB.import_wallpaper(
                original,
                {
                    "name": "Personal art",
                    "creator": "Local creator",
                    "source_url": "",
                    "license_name": "Personal use only",
                    "license_url": "",
                    "redistribution_status": "personal-only",
                    "theme": "blackglass",
                },
                state_path=state_path,
            )
            self.assertEqual(entry["redistribution_status"], "personal-only")
            self.assertEqual(entry["creator"], "Local creator")
            state = HUB._read_state(state_path)
            state = HUB.set_favorite(entry["id"], True, state, state_path)
            state = HUB.assign_wallpaper(
                "blackglass", entry, state, state_path, theme_root
            )
            self.assertEqual(state["assignments"]["blackglass"], str(original.resolve()))
            self.assertIn(entry["id"], state["favorites"])

            HUB.remove_entry(entry["id"], state, state_path)
            self.assertEqual(original.read_bytes(), PNG)
            after = HUB._read_state(state_path)
            self.assertEqual(after["entries"], [])
            self.assertEqual(after["favorites"], [])
            self.assertEqual(after["assignments"]["blackglass"], str(original.resolve()))

    def test_import_rejects_invalid_image_without_registering_it(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            invalid = root / "not-an-image.png"
            invalid.write_bytes(b"not an image")
            with self.assertRaisesRegex(HUB.WallpaperError, "supported"):
                HUB.import_wallpaper(invalid, state_path=root / "state.json")
            self.assertFalse((root / "state.json").exists())

    def test_download_uses_original_url_verifies_image_and_never_overwrites(self):
        class FakeResponse(io.BytesIO):
            headers = {"Content-Length": str(len(PNG))}

            def __enter__(self):
                return self

            def __exit__(self, *_):
                self.close()

        class FakeOpener:
            def __init__(self):
                self.urls = []

            def open(self, request, timeout):
                self.urls.append(request.full_url)
                return FakeResponse(PNG)

        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            state_path = root / "state.json"
            library = root / "library"
            state = {"version": 1, "assignments": {}, "favorites": [], "entries": []}
            entry = HUB.register_source(
                self.metadata(
                    id="ignored",
                    name="Art",
                    source_url="https://creator.example/art.png",
                    redistribution_status="download-only",
                ),
                state,
                state_path,
            )
            opener = FakeOpener()
            with mock.patch.object(HUB.urllib.request, "build_opener", return_value=opener):
                first = HUB.download_wallpaper(entry, state, state_path, library)
                second = HUB.download_wallpaper(entry, state, state_path, library)

            self.assertNotEqual(first, second)
            self.assertEqual(first.read_bytes(), PNG)
            self.assertEqual(second.read_bytes(), PNG)
            self.assertEqual(opener.urls, [entry["source_url"], entry["source_url"]])
            self.assertEqual(state["entries"][0]["local_file"], str(second))

    def test_download_failure_and_invalid_download_leave_no_partial_file(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            library = root / "library"
            entry = self.metadata(
                source_url="https://creator.example/art.png",
                redistribution_status="download-only",
            )

            class FailedOpener:
                def open(self, *_args, **_kwargs):
                    raise urllib.error.URLError("offline")

            with mock.patch.object(HUB.urllib.request, "build_opener", return_value=FailedOpener()):
                with self.assertRaisesRegex(HUB.WallpaperError, "original source"):
                    HUB.download_wallpaper(entry, library_root=library)
            self.assertFalse(library.exists())

            class InvalidResponse(io.BytesIO):
                headers = {}

                def __enter__(self):
                    return self

                def __exit__(self, *_):
                    self.close()

            class InvalidOpener:
                def open(self, *_args, **_kwargs):
                    return InvalidResponse(b"not an image")

            with mock.patch.object(HUB.urllib.request, "build_opener", return_value=InvalidOpener()):
                with self.assertRaisesRegex(HUB.WallpaperError, "supported"):
                    HUB.download_wallpaper(entry, library_root=library)
            self.assertEqual(list(library.iterdir()), [])

    def test_download_refuses_cross_origin_redirects(self):
        handler = HUB._SameOriginRedirect()
        request = urllib.request.Request("https://creator.example/wallpaper.png")
        with self.assertRaisesRegex(HUB.WallpaperError, "redirect"):
            handler.redirect_request(
                request, None, 302, "Found", {}, "https://mirror.example/wallpaper.png"
            )

    def test_theme_generator_uses_persistent_assignment_for_desktop_and_lock_screen(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            home = root / "home"
            config_root = home / ".config"
            rice = config_root / "rices/blackglass"
            default_wallpaper = rice / "wallpaper/wallpaper.png"
            default_wallpaper.parent.mkdir(parents=True)
            default_wallpaper.write_bytes(PNG)
            assigned = root / "wallpapers/personal art.png"
            assigned.parent.mkdir()
            assigned.write_bytes(PNG)
            palette_dir = config_root / "yummyfiles/themes/blackglass"
            palette_dir.mkdir(parents=True)
            palette_source = ROOT / "themes/palettes/blackglass/theme.json"
            (palette_dir / "theme.json").write_bytes(palette_source.read_bytes())
            experience_source = ROOT / "themes/theme-experiences.json"
            experiences = json.loads(experience_source.read_text(encoding="utf-8"))
            (config_root / "yummyfiles/theme-experiences.json").write_text(
                json.dumps({
                    "version": 1,
                    "themes": {"blackglass": experiences["themes"]["blackglass"]},
                }),
                encoding="utf-8",
            )
            assignment_state = config_root / "yummyfiles/wallpaper-hub.json"
            assignment_state.write_text(
                json.dumps({"version": 1, "assignments": {"blackglass": str(assigned)}}),
                encoding="utf-8",
            )
            environment = {
                **os.environ,
                "HOME": str(home),
                "XDG_CONFIG_HOME": str(config_root),
            }
            result = subprocess.run(
                [str(GENERATOR), "blackglass"],
                capture_output=True,
                text=True,
                env=environment,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            hyprpaper = (rice / "hypr/hyprpaper.conf").read_text(encoding="utf-8")
            hyprlock = (rice / "hyprlock/hyprlock.conf").read_text(encoding="utf-8")
            waybar = json.loads((rice / "waybar/config.jsonc").read_text(encoding="utf-8"))
            waybar_style = (rice / "waybar/style.css").read_text(encoding="utf-8")
            notification_center = (rice / "rofi/notification-center.rasi").read_text(encoding="utf-8")
            gtk_settings = (rice / "gtk/settings.ini").read_text(encoding="utf-8")
            self.assertIn(str(assigned), hyprpaper)
            self.assertIn(str(assigned), hyprlock)
            self.assertIn("gtk-theme-name=adw-gtk3-dark", gtk_settings)
            self.assertIn("custom/notifications", waybar["modules-right"])
            self.assertEqual(
                waybar["custom/notifications"]["on-click"],
                str(home / ".config/scripts/notification-center"),
            )
            self.assertIn("#custom-notifications", waybar_style)
            self.assertIn("border-radius: 999px;", waybar_style)
            self.assertIn("location: east;", notification_center)
            self.assertIn("height: 100%;", notification_center)


if __name__ == "__main__":
    unittest.main()
