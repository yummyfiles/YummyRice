import io
import json
import os
import pathlib
import subprocess
import tarfile
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
INSTALLER = ROOT / "install-yummyrice"


class InstallerTests(unittest.TestCase):
    def run_installer(self, home, *arguments):
        return subprocess.run(
            [
                str(INSTALLER),
                "--target-home",
                str(home),
                "--no-activate",
                *arguments,
            ],
            capture_output=True,
            text=True,
        )

    def test_staged_install_isolated_and_backs_up_user_conflicts(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = pathlib.Path(temporary) / "home"
            profile = home / ".config/rices/blackglass/hypr/hyprland.lua"
            wallpaper = home / ".config/rices/blackglass/wallpaper/wallpaper.png"
            profile.parent.mkdir(parents=True)
            wallpaper.parent.mkdir(parents=True)
            profile.write_text("-- keep this user configuration\n", encoding="utf-8")
            wallpaper.write_bytes(b"user wallpaper")

            aborted = self.run_installer(home, "--conflicts", "abort")
            self.assertNotEqual(aborted.returncode, 0)
            self.assertIn("no files were changed", aborted.stderr)
            self.assertEqual(profile.read_text(encoding="utf-8"), "-- keep this user configuration\n")
            self.assertFalse((home / ".config/yummyfiles").exists())

            installed = self.run_installer(home, "--yes", "--conflicts", "backup")
            self.assertEqual(installed.returncode, 0, installed.stdout + installed.stderr)
            self.assertEqual(wallpaper.read_bytes(), b"user wallpaper")

            source_themes = {
                path.name for path in (ROOT / "themes/rices").iterdir() if path.is_dir()
            }
            target_themes = {
                path.name for path in (home / ".config/rices").iterdir() if path.is_dir()
            }
            self.assertEqual(target_themes, source_themes)
            for theme in source_themes:
                root = home / ".config/rices" / theme
                self.assertTrue((root / "fastfetch/config.jsonc").is_file(), theme)
                self.assertTrue((root / "hypr/hyprpaper.conf").is_file(), theme)
                waybar_config = json.loads(
                    (root / "waybar/config.jsonc").read_text(encoding="utf-8")
                )
                self.assertTrue(
                    waybar_config["hyprland/workspaces"]["disable-scroll"],
                    theme,
                )
                self.assertIn(
                    str(home / ".config/scripts/power-menu"),
                    (root / "waybar/config.jsonc").read_text(encoding="utf-8"),
                    theme,
                )
                profile_content = (root / "hypr/hyprland.lua").read_text(encoding="utf-8")
                self.assertIn('exec_cmd("xdg-open about:blank")', profile_content, theme)
                self.assertNotIn("flatpak run app.zen_browser.zen", profile_content, theme)
                self.assertIn("for i = 1, 5 do", profile_content, theme)
                self.assertNotIn('workspace = "e+1"', profile_content, theme)
                self.assertNotIn('workspace = "e-1"', profile_content, theme)

            for theme in ("blackglass", "catppuccin"):
                root = home / ".config/rices" / theme / "waybar"
                config = json.loads((root / "config.jsonc").read_text(encoding="utf-8"))
                css = (root / "style.css").read_text(encoding="utf-8")
                source_css = (
                    ROOT / "themes/rices" / theme / "waybar/style.css"
                ).read_text(encoding="utf-8")
                self.assertGreaterEqual(config["spacing"], 8, theme)
                self.assertEqual(css, source_css, theme)
                self.assertRegex(
                    css,
                    r"window#waybar\s*\{\s*background:\s*transparent;",
                    theme,
                )
                self.assertIn("#custom-brand", css, theme)
                self.assertIn("#workspaces", css, theme)
                self.assertIn("border-radius: 999px", css, theme)
                self.assertRegex(css, r"margin:\s*4px 3px;", theme)
            self.assertTrue((home / ".config/scripts/notification-center").is_file())
            for command in ("install-yummyrice", "uninstall-yummyrice", "dotfiles-setup"):
                launcher = home / ".local/bin" / command
                self.assertTrue(launcher.is_file(), command)
                self.assertTrue(launcher.stat().st_mode & 0o111, command)
            self.assertNotEqual(
                profile.read_text(encoding="utf-8"),
                "-- keep this user configuration\n",
            )

            backup_roots = list(
                (home / ".local/state/yummyrice/backups").glob("install-*")
            )
            self.assertEqual(len(backup_roots), 1)
            self.assertEqual(
                (backup_roots[0] / ".config/rices/blackglass/hypr/hyprland.lua").read_text(
                    encoding="utf-8"
                ),
                "-- keep this user configuration\n",
            )

    def test_target_home_cannot_point_at_the_real_home(self):
        result = self.run_installer(pathlib.Path.home(), "--dry-run")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--target-home must differ", result.stderr)

    def test_bootstrap_dry_run_cleans_temporary_directory(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            bootstrap = root / "standalone" / "install-yummyrice"
            bootstrap.parent.mkdir()
            bootstrap.write_bytes(INSTALLER.read_bytes())
            bootstrap.chmod(0o755)

            archive = root / "fixture.tar.gz"
            fixture_installer = (
                b"#!/usr/bin/env bash\n"
                b"[[ \"$1\" == --dry-run ]]\n"
                b"[[ \"${YUMMYRICE_TEST_FAIL:-}\" != 1 ]] || exit 23\n"
                b"printf 'bootstrap dry-run reached\\n'\n"
            )
            with tarfile.open(archive, "w:gz") as bundle:
                bootstrap_entry = tarfile.TarInfo("YummyRice/install-yummyrice")
                bootstrap_entry.mode = 0o755
                bootstrap_entry.size = INSTALLER.stat().st_size
                with INSTALLER.open("rb") as source:
                    bundle.addfile(bootstrap_entry, source)
                entry = tarfile.TarInfo("YummyRice/bin/yummyrice-install")
                entry.mode = 0o755
                entry.size = len(fixture_installer)
                bundle.addfile(entry, io.BytesIO(fixture_installer))

            fake_bin = root / "bin"
            fake_bin.mkdir()
            fake_curl = fake_bin / "curl"
            fake_curl.write_text(
                "#!/usr/bin/env bash\n"
                "while (($#)); do\n"
                "  if [[ \"$1\" == -o ]]; then shift; output=\"$1\"; fi\n"
                "  shift\n"
                "done\n"
                "cp -- \"$YUMMYRICE_TEST_ARCHIVE\" \"$output\"\n",
                encoding="utf-8",
            )
            fake_curl.chmod(0o755)
            temporary_downloads = root / "tmp"
            temporary_downloads.mkdir()

            environment = os.environ.copy()
            environment.update({
                "PATH": f"{fake_bin}:{environment['PATH']}",
                "TMPDIR": str(temporary_downloads),
                "YUMMYRICE_TEST_ARCHIVE": str(archive),
                "HOME": str(root / "home"),
                "XDG_DATA_HOME": str(root / "data"),
            })
            result = subprocess.run(
                [str(bootstrap), "--dry-run"],
                capture_output=True,
                text=True,
                env=environment,
            )

            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("bootstrap dry-run reached", result.stdout)
            self.assertNotIn("unbound variable", result.stderr)
            self.assertEqual(list(temporary_downloads.iterdir()), [])

            environment["YUMMYRICE_TEST_FAIL"] = "1"
            failed = subprocess.run(
                [str(bootstrap), "--dry-run"],
                capture_output=True,
                text=True,
                env=environment,
            )
            self.assertEqual(failed.returncode, 23)
            self.assertNotIn("unbound variable", failed.stderr)
            self.assertEqual(list(temporary_downloads.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
