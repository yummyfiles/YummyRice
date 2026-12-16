# Unified theme-system migration

## Why this migration exists

The original repository describes six independent rice folders and contains a legacy installer that installs one folder at a time. The current local desktop has moved to one shared Hyprland setup, one theme selector, and six palette-driven themes.

The repository must reflect the tested local implementation, not recreate it from scratch.

## Source implementation required

Before replacing the legacy installer and switcher, package the current working versions of:

- `theme-select`
- `switch-rice`
- `rice-common.sh`
- `rofi-rices`
- `theme-generate`
- all six `theme.json` files
- shared base configs and generator templates
- any helper scripts and required assets

The maintainer's local source lives under `~/.config/rices/`, `~/.config/yummyfiles/themes/`, `~/.config/scripts/`, and `~/.local/bin/`. Only project-owned files should be copied. Do not publish machine-specific configuration, profile identifiers, caches, logs, backups, or unrelated dotfiles.

## Migration rules

1. Preserve Git history and the existing `main` branch.
2. Keep the migration on a dedicated branch until reviewed.
3. Port the real scripts and templates; do not invent replacements that only resemble the local behavior.
4. Update installation and recovery scripts to match the unified architecture.
5. Validate shell syntax, JSON metadata, generated configuration, and switching behavior.
6. Test optional integrations without requiring every optional application.
7. Remove the old independent-rice installer only after its replacement is complete and tested.

## Current repository state

The old theme directories contain metadata and short descriptions, not the live unified theme configurations. The legacy `install.sh` and `bin/dotfiles-setup` still implement the old one-rice-at-a-time workflow. They are intentionally retained during this migration until the real unified scripts are available.
