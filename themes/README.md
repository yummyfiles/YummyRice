# Themes and palette format

Each theme will live under its own stable, lowercase ID:

- `catppuccin`
- `hyprland-plus`
- `matrix`
- `monochrome`
- `redblack`
- `spiderman`

Each theme directory should contain a `theme.json` with metadata and a complete palette. The palette is the single source of truth for generated application colors.

Required palette keys:

`bg`, `bg2`, `surface`, `surface2`, `text`, `text2`, `accent`, `accent2`, `border`, `selection`, `error`, `warning`, `success`.

Keep theme-specific assets in the same theme directory. Shared templates belong outside individual theme folders.

The actual palette values must be migrated from the working local implementation. Do not guess replacements during repository migration.
