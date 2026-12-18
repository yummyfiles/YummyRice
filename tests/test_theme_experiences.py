import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
UPDATER = ROOT / "scripts/apply-theme-experiences.py"


class ThemeExperienceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = pathlib.Path(self.temp.name)
        self.rices = self.root / "rices"
        self.profile = self.rices / "blackglass/hypr/hyprland.lua"
        self.profile.parent.mkdir(parents=True)
        self.metadata = self.root / "experiences.json"
        self.metadata.write_text(
            json.dumps({
                "version": 1,
                "themes": {
                    "blackglass": {
                        "hyprland": {
                            "curve": {"name": "glass", "coords": [0.22, 1, 0.36, 1]},
                            "fade_curve": {"name": "glassfade", "coords": [0.2, 0.8, 0.2, 1]},
                            "window_duration": 4,
                            "out_duration": 3,
                            "fade_duration": 4,
                            "workspace_duration": 3,
                            "window_effect": "slide",
                            "workspace_effect": "fade",
                        }
                    }
                },
            }),
            encoding="utf-8",
        )
        self.original = (
            'hl.config({\n'
            '    animations = { enabled = true },\n'
            '})\n'
            'local mainMod = "SUPER"\n'
            'hl.bind(mainMod .. " + B", hl.dsp.exec_cmd("flatpak run app.zen_browser.zen"))\n'
            'hl.bind(mainMod .. " + T", hl.dsp.exec_cmd("theme-select"))\n'
            'hl.bind(mainMod .. " + SHIFT + R", hl.dsp.exec_cmd("~/.config/scripts/rofi-rices"))\n'
        )
        self.profile.write_text(self.original, encoding="utf-8")
        self.backup = self.root / "backup"

    def run_updater(self):
        env = os.environ.copy()
        env["HOME"] = str(self.root)
        return subprocess.run(
            [
                sys.executable,
                str(UPDATER),
                "--rice-root",
                str(self.rices),
                "--experience-file",
                str(self.metadata),
                "--backup-dir",
                str(self.backup),
            ],
            capture_output=True,
            text=True,
            env=env,
        )

    def test_profile_gets_theme_motion_and_shortcut_with_original_backup(self):
        result = self.run_updater()
        self.assertEqual(result.returncode, 0, result.stderr)
        updated = self.profile.read_text(encoding="utf-8")
        self.assertIn('"windows, 1, 4, glass, slide"', updated)
        self.assertEqual(updated.count("notification-center"), 1)
        self.assertEqual(updated.count("wallpaper-hub"), 1)
        self.assertIn(str(self.root / ".config/scripts/theme-select"), updated)
        self.assertIn(str(self.root / ".config/scripts/rofi-rices"), updated)
        self.assertIn('exec_cmd("xdg-open about:blank")', updated)
        self.assertNotIn("flatpak run app.zen_browser.zen", updated)
        self.assertEqual(
            (self.backup / "blackglass/hypr/hyprland.lua").read_text(encoding="utf-8"),
            self.original,
        )

        again = self.run_updater()
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertIn("already up to date", again.stdout)

    def test_existing_relative_notification_command_is_migrated(self):
        relative_binding = 'hl.bind(mainMod .. " + N", hl.dsp.exec_cmd("notification-center"))\n'
        self.profile.write_text(self.original + relative_binding, encoding="utf-8")

        result = self.run_updater()
        self.assertEqual(result.returncode, 0, result.stderr)
        updated = self.profile.read_text(encoding="utf-8")
        self.assertIn(str(self.root / ".config/scripts/notification-center"), updated)
        self.assertNotIn('exec_cmd("notification-center")', updated)

    def test_conflicting_super_n_binding_fails_without_modifying_profile(self):
        conflicting = self.original + 'hl.bind(mainMod .. " + N", hl.dsp.exec_cmd("other-tool"))\n'
        self.profile.write_text(conflicting, encoding="utf-8")
        result = self.run_updater()

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("already bound to another command", result.stderr)
        self.assertEqual(self.profile.read_text(encoding="utf-8"), conflicting)
        self.assertFalse(self.backup.exists())


if __name__ == "__main__":
    unittest.main()
