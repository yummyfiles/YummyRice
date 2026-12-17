# YummyRice

YummyRice is a complete theme system for Arch Linux and Hyprland. It brings wallpaper, colors, window animations, Waybar, Rofi, Kitty, Mako, Fastfetch, GTK, Qt, and other included application settings together under one theme selector.

Switching a theme applies its configuration and wallpaper as one change. The project keeps theme data, scripts, palettes, and generated outputs in one repository rather than relying on a separate personal dotfiles checkout.

## Themes

| Theme | Style |
| --- | --- |
| Black Glass | Minimal black and white, translucent surfaces, soft blur |
| Catppuccin | Soft Mocha colors, rounded floating Waybar |
| Matrix | Terminal-inspired black and green |
| Monochrome | High-contrast black and white |
| RedBlack | Pure black with red accents |
| Hyprland Plus | Dark slate with cyan and blue |
| Spider-Man | Original red and blue palette |
| Tobey Maguire | Red, silver, blue, and grey |
| Miles Morales Advanced Tech | Metallic black and glowing red |
| Tom Holland Upgraded Suit | Red, black, and white |
| Insomniac Advanced Suit | Subtle red, white, and blue |
| Andrew Garfield TASM 1 | Vibrant blue and red |
| Miles Morales Classic Suit | Red and black |
| Programmable Matter | Futuristic metallic black and pure-red glow |
| Batman | Dark cinematic palette |
| Deadpool | High-contrast black and red |
| Space | Deep violet and cosmic accents |

Theme profiles are in `themes/rices/`; palette manifests and theme metadata are in `themes/palettes/` and `themes/theme-experiences.json`. The included wallpapers are generated from the project palettes. Franchise artwork from personal installations is not redistributed in this repository.

## Features

- A shared theme selector, bound to **Super+T**, with Spider-Man variants grouped under Spider-Man.
- Theme-specific Hyprland transitions and lightweight UI feedback.
- Floating pill-style Waybar layouts for Black Glass and Catppuccin; other themes keep their own layouts.
- One theme-aware notification center, opened with **Super+N**, using the existing Mako daemon. It shows current notifications and Mako's dismissed-notification history, groups notifications by application, and supports clearing or restoring notifications. History is provided by Mako and may not survive restarting its daemon.
- Per-theme Fastfetch configurations that follow the active theme.
- Palette-based generation for GTK, Rofi, Qt/Kvantum, and other supported theme outputs.
- A portable installer that backs up conflicting files, preserves existing wallpapers by default, and can be safely rerun.

The notification center is one shared implementation, not a second notification daemon. Theme and app integrations that need an application restart are not forcibly restarted.

## Install

Supported environment: Arch Linux (and compatible pacman-based systems) with Hyprland **0.56 or newer**. The installer installs missing required packages from the official repositories, then installs all 17 themes, scripts, assets, generated configurations, and launchers.

To install directly from GitHub without cloning the repository:

```bash
curl -fsSL https://raw.githubusercontent.com/yummyfiles/YummyRice/main/install-yummyrice | bash
```

If you already have a checkout, run `./install-yummyrice` from its root instead.

The installer needs root privileges (a root shell, `sudo`, or `doas`) to install system packages. If it cannot install `/usr/local/bin` launchers, it still installs the commands in `~/.local/bin`.

After installation, `install-yummyrice`, `uninstall-yummyrice`, and `dotfiles-setup` are installed in `~/.local/bin` and, when available, `/usr/local/bin`. If your shell cannot find a command, add `~/.local/bin` to `PATH` and start a new shell.

The installer checks existing configuration files before replacing them. Interactively, choose whether to back up and replace conflicts or abort. Existing wallpaper files are preserved unless `--replace-wallpapers` is explicitly supplied. Backups are stored under `~/.local/state/yummyrice/backups/`.

Useful installer options:

```bash
install-yummyrice --help
install-yummyrice --theme blackglass
install-yummyrice --dry-run
install-yummyrice --no-activate
install-yummyrice --with-optional
```

`--yes` runs non-interactively, installs missing required packages, and backs up configuration conflicts before replacing them. `--skip-packages` is useful when dependencies are managed separately; installation still stops if required packages are missing. Optional packages include FFmpeg, Flatpak, Hypridle, and emoji fonts.

If Hyprland or another desktop component was installed during setup, log out and back in to start the new session and services.

## Use and update

- Press **Super+T** to select a theme.
- Press **Super+N** to open the notification center.
- Run `list-rices` or `dotfiles-setup list` to see theme IDs.
- Run `switch-rice THEME_ID` or `dotfiles-setup use THEME_ID` to switch from a terminal.
- Run `current-rice` or `dotfiles-setup current` to see the active theme.
- Run `install-yummyrice --update` to download the latest repository version and update the installation.

Switching themes updates the active wallpaper and supported application configurations. The Fastfetch configuration is linked to the active theme automatically; no manual selection is needed.

## Uninstall

Run `uninstall-yummyrice` in a terminal and confirm. It detaches active theme links, restores originals that were stashed behind those links, and removes YummyRice launcher commands. It intentionally keeps the theme source, installed theme files, user wallpapers, packages, and backups so personal data is not deleted. Other app-specific settings may remain; review the saved backups under `~/.local/state/yummyrice/backups/` before manually restoring or removing anything.

## Troubleshooting

- **Unsupported system or missing Hyprland:** The installer supports Arch Linux and pacman-based derivatives only. Install or enable Hyprland 0.56+ before retrying if package installation is disabled.
- **A command is not found after install:** Add `~/.local/bin` to `PATH`, or use the command in `/usr/local/bin` if it was installed there.
- **Configuration conflicts:** Re-run interactively to choose backup-and-replace or abort. `--conflicts abort` refuses all detected conflicts; `--conflicts backup` preserves the old files before replacement.
- **The notification center is empty:** It displays Mako's current notifications and dismissed history. Mako's history is in-memory and can be cleared when Mako restarts.
- **A wallpaper did not change:** Existing wallpapers are preserved by default. To replace them, run `install-yummyrice --replace-wallpapers` and choose the intended theme.
- **Apps still show the previous theme:** Some apps read their configuration only at startup. Restart those apps or log out and back in; the installer does not force-close them.

## Development

```text
themes/rices/       Complete per-theme configuration trees
themes/palettes/    Theme palettes and generator inputs
themes/             Shared theme experience metadata
scripts/            Theme switching, generators, and desktop utilities
packages/           Required and optional Arch package manifests
bin/                Installer, uninstaller, and command helpers
tests/              Focused configuration and installer tests
```

Run the focused tests with:

```bash
python3 -B -m unittest discover -s tests -v
```

`install.sh` remains as a compatibility entry point for the unified installer. The legacy `--desktop-upgrade` option is still available for existing installations.

---

Made by [yummyfiles](https://github.com/yummyfiles).
