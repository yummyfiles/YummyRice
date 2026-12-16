# HYPRSETUPS // Unified Hyprland Theme System

A single Hyprland desktop setup with one theme selector and six visual identities.

**HYPRSETUPS is moving from a collection of separate rice folders to one shared desktop configuration.** The goal is to install the setup once, then switch themes without maintaining six copies of the same application configuration.

## Themes

| Theme | Identity |
|---|---|
| Catppuccin | Catppuccin Mocha-inspired, soft surfaces and muted accents |
| Hyprland Plus | Dark slate with cyan accents |
| Matrix | Near-black surfaces and Matrix green |
| Monochrome | High-contrast black and white |
| RedBlack | Black, white, and red |
| Spider-Man | Dark navy with red and blue accents |

## How the unified setup is intended to work

- One shared desktop configuration.
- One theme selector, opened with `Super + T`.
- A palette definition for each theme.
- Generated application configuration derived from the selected palette.
- Theme-specific wallpapers and assets.
- Optional integrations for applications that support their own theming mechanisms.

The theme engine is designed to cover Hyprland, Waybar, Rofi, Kitty, Mako, Hyprpaper, Hyprlock, GTK, Qt, xsettingsd, btop, cava, Firefox, VS Code, and Spotify/Spicetify where installed and supported.

Some application changes apply immediately; others take effect the next time the application starts. Unsupported applications are documented rather than force-themed.

## Repository status

This branch is the public-repository migration foundation. The current `main` branch still contains the older rice-collection layout. The complete working theme engine currently lives in the author's local Arch Linux configuration and must be migrated into this repository before the installer can be considered ready.

See:
- [Architecture](docs/architecture.md)
- [Local migration checklist](docs/local-migration.md)
- [Theme and palette format](themes/README.md)
- [Wallpaper collections](wallpapers/README.md)

## Safety and compatibility

The project targets Arch Linux with Hyprland. Application integrations are optional and should be skipped gracefully when their applications are not installed.

The installer must back up existing configuration before changing it. It must never remove unrelated user data, personal projects, or existing application settings without explicit consent.

## Development

Contributions should keep the shared architecture intact:

1. Add or update a theme palette under `themes/<theme-id>/`.
2. Add theme assets, including wallpapers, under that theme's directory.
3. Update the generator only when a new application integration is genuinely supported.
4. Document whether an integration applies live, on next launch, or requires manual setup.
5. Validate generated configuration and switching before publishing.

Do not add six duplicated copies of shared application configuration.

---

**YUMMYFILES // DEV**  
Maintained by [@yummyfiles](https://github.com/yummyfiles)
