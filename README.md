# YummyRice

my desktop. my themes. my configs.

YummyRice is my theme system for Arch Linux and Hyprland. The goal is simple: pick a theme once, and have the whole desktop match without me changing a pile of configs by hand.

I don't want every theme to be the same desktop with different colors. Each one has its own look, while a shared selector and scripts handle the switching.

## // THE THEMES

| Theme | Style |
| --- | --- |
| Black Glass | Pure black and white, glassy surfaces, soft blur |
| Catppuccin | Soft Mocha colors and a floating pill-style Waybar |
| Matrix | Black, Matrix green, terminal-inspired |
| Monochrome | High-contrast black and white |
| RedBlack | Pure black with red accents |
| Hyprland Plus | Dark slate with cyan and blue |
| Spider-Man | Red and blue |
| Tobey Maguire | Red, silver, blue, and grey |
| Miles Morales Advanced Tech | Metallic black and glowing red |
| Tom Holland Upgraded Suit | Red, black, and white |
| Insomniac Advanced Suit | Subtle red, white, and blue |
| Andrew Garfield TASM 1 | Vibrant blue and red |
| Miles Morales Classic Suit | Red and black |
| Programmable Matter | Futuristic black metal and pure-red glow |
| Batman | Dark and cinematic |
| Deadpool | Black and red |
| Space | Deep violet and cosmic accents |

The folders in `themes/rices/` are the actual theme profiles the selector switches between. Each one needs its own app settings and visual details. The shared palettes, generator, and switching scripts keep the system itself in one place.

The wallpapers included here are generated from the theme palettes. I haven't included the franchise wallpapers from my local setup because I can't confirm they're okay to redistribute.

## // WHAT'S INCLUDED

- **One theme selector:** press **Super+T**. Spider-Man variants are grouped under Spider-Man.
- **Theme-specific motion:** Hyprland transitions and small bits of UI feedback that fit each theme.
- **Waybar:** Black Glass and Catppuccin get floating pill layouts; the other themes keep their own bar styles.
- **Notification center:** press **Super+N**, or click the bell pill in the Black Glass Waybar, for current notifications and Mako's dismissed history in a right-side sidebar. It groups by app, shows the time, and lets me clear or restore notifications. It's one shared center using Mako—not another daemon. Mako's history is in memory, so it may disappear when Mako restarts.
- **Fastfetch:** each theme has its own look, and switching themes updates the active config.
- **App theming:** generated settings for GTK, Qt/Kvantum, Rofi, Kitty, Mako, and the other supported apps.
- **Wallpaper Hub:** press **Super+W** to open its compact popup and preview, search, filter, favorite, assign, and randomize wallpapers for each theme.
- **Safe switching:** the installer backs up conflicting files, keeps existing wallpapers by default, and can be run again.

Some apps only reload their settings when they restart. I leave those alone instead of force-closing them.

## // INSTALL

Right now, YummyRice supports Arch Linux and compatible pacman-based systems with Hyprland **0.56 or newer**. The installer pulls in the required packages, including `adw-gtk-theme` for dark GTK apps, GTK 3 and Python GObject for Wallpaper Hub, all 17 themes, their configs and assets, and the theme tools.

No need to clone the repo first:

```bash
curl -fsSL https://raw.githubusercontent.com/yummyfiles/YummyRice/main/install-yummyrice | bash
```

Already have the repo? Run this from its root:

```bash
./install-yummyrice
```

The installer needs root access, either directly or through `sudo` or `doas`, to install system packages. If it can't write to `/usr/local/bin`, it still puts the commands in `~/.local/bin`. If your shell can't find them afterward, add that folder to `PATH` and open a new shell.

If a config would be replaced, the installer lets me back it up and continue or stop. Existing wallpaper files are kept unless I pass `--replace-wallpapers`. Backups go in `~/.local/state/yummyrice/backups/`.

Useful options:

```bash
install-yummyrice --help
install-yummyrice --theme blackglass
install-yummyrice --dry-run
install-yummyrice --no-activate
install-yummyrice --with-optional
```

`--yes` runs without prompts, installs missing required packages, and backs up conflicting configs before replacing them. `--skip-packages` skips package installation, but the installer still stops if something required is missing. Optional packages include FFmpeg, Flatpak, Hypridle, and emoji fonts.

If setup installs or upgrades Hyprland, log out and back in to start the new session.

## // SWITCHING AND UPDATING

- Press **Super+T** to pick a theme.
- Press **Super+N** or click Black Glass's Waybar bell to open the notification sidebar.
- Press **Super+W** to open the Wallpaper Hub popup.
- Run `list-rices` or `dotfiles-setup list` to see the theme IDs.
- Run `switch-rice THEME_ID` or `dotfiles-setup use THEME_ID` to switch from a terminal.
- Run `current-rice` or `dotfiles-setup current` to see what's active.
- Run `install-yummyrice --update` to grab the latest version and update the install.

The selector switches the active theme's configs and its saved wallpaper together. Fastfetch follows the active theme automatically.

## // WALLPAPERS

Wallpaper Hub shows the existing theme backgrounds and anything I import or register. Select one to preview it and see its theme and licensing details. Search and the license/theme filters help narrow the list.

- **Use for current theme** saves the selected local image for the active theme and applies it. **Assign to selected theme** saves it for another theme; that assignment is applied the next time I switch to it.
- **Random for current theme** picks from local wallpapers for that theme, including unassigned imports.
- **Import image** adds a reference to a file already on my computer. It does not move, edit, or delete the original.
- **Add source entry** saves the creator, original URL, license details, and redistribution status I provide. It does not download anything. For download-only entries, I have to press **Download from source**; the hub uses the saved HTTPS source, rejects redirects to other hosts, verifies the image, and stores its own copy under `${XDG_DATA_HOME:-~/.local/share}/yummyrice/wallpapers/`.
- Favorites and theme assignments are kept in `~/.config/yummyfiles/wallpaper-hub.json`. Removing an imported entry only removes its library record; it leaves the file and any saved theme assignment alone.

The repo has no verified wallpaper license catalog. Existing generated theme images are therefore shown as **Unknown**, not assumed to be redistributable. Unknown and personal-only images are never automatically downloaded. Source and license details added in the hub are supplied by me; the app doesn't verify license claims. Attribution by itself is not treated as permission to redistribute. Don't add a license or redistribution claim unless the original source confirms it.

## // UNINSTALL

Run `uninstall-yummyrice` in a terminal and confirm. It detaches the active theme links, restores originals that were stashed behind those links, and removes the YummyRice launcher commands.

It intentionally leaves the theme files, wallpapers, Wallpaper Hub library and assignments, installed packages, source repo, and backups alone—I don't want an uninstall to delete personal stuff. Some app-specific settings may remain; review `~/.local/state/yummyrice/backups/` before manually restoring or removing anything.

## // IF SOMETHING'S OFF

- **Unsupported system or missing Hyprland:** The installer supports Arch and pacman-based distros, and needs Hyprland 0.56+. If package installation is disabled, install the required packages first.
- **Command not found:** Add `~/.local/bin` to `PATH`, or use the copy in `/usr/local/bin` if it was installed there.
- **Config conflict:** Rerun interactively to back up and replace, or abort. `--conflicts abort` stops on conflicts; `--conflicts backup` saves the old files first.
- **Notification center is empty:** It shows Mako's current notifications and dismissed history. Mako clears that history when it restarts.
- **Wallpaper didn't change:** Existing wallpapers are kept by default. Use `install-yummyrice --replace-wallpapers` if I want the included palette wallpaper instead.
- **An app still has the old look:** Some apps only reload on startup. Restart that app, or log out and back in; YummyRice won't force-close it.

## // PROJECT LAYOUT

```text
themes/rices/       The actual theme profiles
themes/palettes/    Palettes and generator inputs
themes/             Shared theme experience settings
scripts/            Theme switching, generators, and desktop tools
packages/           Required and optional Arch packages
bin/                Installer, uninstaller, and command helpers
tests/              Focused tests
```

Run the tests with:

```bash
python3 -B -m unittest discover -s tests -v
```

`install.sh` is still here for compatibility and forwards to the unified installer. The old `--desktop-upgrade` option is still supported too.

---

made by [yummyfiles](https://github.com/yummyfiles)
