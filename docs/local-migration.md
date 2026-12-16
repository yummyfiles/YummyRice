# Local implementation migration checklist

The production implementation currently lives on the author's Arch Linux machine. This checklist prevents the public repository from pretending that an incomplete scaffold is the finished theme engine.

## Source files to migrate

Review and selectively migrate the working versions of:

- `~/.config/yummyfiles/themes/<theme>/theme.json` (all six themes)
- `~/.config/scripts/theme-select`
- `~/.config/scripts/theme-generate`
- `switch-rice`
- `rice-common.sh`
- `rofi-rices`
- Shared Hyprland, Waybar, Rofi, Kitty, Mako, Hyprpaper, and Hyprlock templates/configuration
- GTK2/3/4, Qt5/Qt6, Kvantum, and xsettingsd integration
- btop and cava templates
- Firefox userChrome integration
- VS Code integration
- Spicetify integration
- Relevant wallpaper assets and metadata
- The current system documentation's theme-integration section

## Do not publish

Exclude:

- Home-directory absolute paths
- Firefox profile identifiers
- Personal application settings unrelated to theming
- Caches, logs, runtime state, and generated backups
- Credentials, tokens, cookies, or account data
- Personal projects and unrelated dotfiles
- Machine-specific package inventories unless rewritten as generic dependency documentation

## Validation before calling migration complete

- All six palette files parse and contain the required keys.
- Shell scripts pass `bash -n`.
- Generated JSON parses.
- Theme IDs and paths are consistent.
- The selector lists all six themes.
- Every theme can be selected repeatedly.
- Failed switches do not corrupt the active theme.
- Backups and detach/restore behavior work.
- No app is force-killed to apply a theme.
- Optional integrations skip cleanly when the app is absent.
- A clean clone can install without relying on files outside the repository.

## Current limitation

The public repository does not currently contain the local generator, switcher, complete palette definitions, or application templates. Do not invent substitutes and label them as migrated. Import the actual reviewed files from the working machine, sanitize them, then run the validation above.
