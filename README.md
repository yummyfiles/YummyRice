# HYPRSETUPS // YUMMYFILES

A unified Hyprland desktop setup with one theme selector and six coordinated visual themes.

**One installation. One desktop architecture. Six themes.**

> This repository is being migrated from the old independent-rice collection to the unified theme system. The public repository does not yet contain the current local theme engine; the migration must bring in the real, tested implementation rather than a guessed replacement.

## // THEMES

| Theme | Visual direction |
| --- | --- |
| **Catppuccin** | Catppuccin Mocha, soft surfaces, muted lavender and mauve |
| **Hyprland Plus** | Dark slate, cyan accents, clean modern UI |
| **Matrix** | Near-black surfaces, terminal green, restrained digital styling |
| **Monochrome** | High-contrast black and white, typography-led |
| **RedBlack** | Black surfaces with a restrained red accent |
| **Spider-Man** | Dark navy with red and blue accents |

Theme previews are in [assets/](assets/). They are visual identifiers, not screenshots of the current live desktop.

## // ONE THEME SYSTEM

The intended architecture uses a single shared desktop configuration and a palette/metadata file for each theme. A theme switch updates the supported application integrations from that theme's shared data.

The local implementation includes a Rofi selector bound to `Super + T`, a shared palette schema, and a generator for application-specific configuration. The repository migration is in progress; do not assume every local integration is already packaged here.

### Planned repository layout

```text
hyprsetups/
├── themes/
│   ├── catppuccin/
│   ├── hyprland-plus/
│   ├── matrix/
│   ├── monochrome/
│   ├── redblack/
│   └── spiderman/
├── config/       # shared desktop configuration
├── templates/    # generated application configuration templates
├── scripts/      # selector, switcher, generator, installer
├── assets/       # previews, icons, wallpapers
└── docs/
```

The final layout will follow the actual implementation and its dependencies; this is a target structure, not a claim that the migration is complete.

## // APPLICATION INTEGRATIONS

The local setup has been developed to cover:

- Hyprland, Waybar, Rofi, Kitty, Mako, Hyprpaper, and Hyprlock
- GTK 2/3/4
- Qt 5/6, qt5ct/qt6ct, and available Kvantum themes
- xsettingsd, btop, and cava
- Firefox userChrome
- Visual Studio Code
- Spotify through Spicetify

Some integrations apply immediately; others take effect when the application is next launched. Availability depends on the application and its installed theming support. See [integration notes](docs/integrations.md).

## // WALLPAPERS

Each theme will support its own wallpaper collection. Wallpaper selection is intended to be independent of theme selection, so changing a wallpaper will not require switching themes.

See [wallpaper guidance](docs/wallpapers.md).

## // STATUS

The old repository contains placeholder theme directories and a legacy installer designed around installing one independent rice at a time. That workflow does not represent the new unified architecture.

**Do not use the legacy installer as the unified theme-system installer.** The installer and switcher will be replaced as part of the code migration after the current tested local scripts are brought into this repository.

## // CONTRIBUTING / DEVELOPMENT

The theme engine should remain understandable and maintainable:

- Keep each theme's palette in one source-of-truth metadata file.
- Generate derived application configuration from shared theme data.
- Avoid six duplicated copies of the same base configuration.
- Detect optional applications and skip unavailable integrations cleanly.
- Back up existing user configuration before installation or replacement.
- Never overwrite unrelated application settings.
- Document limitations instead of claiming unsupported integrations.
- Keep personal paths, profile identifiers, caches, backups, and machine-specific state out of the repository.

## // LICENSE

See the repository license file if present. Respect the licenses of upstream themes, fonts, icons, wallpapers, and other bundled assets.

---

**YUMMYFILES // DEV** · [GitHub](https://github.com/yummyfiles)
