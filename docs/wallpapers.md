# Wallpapers

Each theme is intended to have a dedicated wallpaper collection.

## Goals

- Keep wallpapers grouped by theme.
- Allow wallpaper selection independently of theme switching.
- Preserve the current wallpaper when changing themes if the user has selected a custom wallpaper, unless they explicitly choose the theme's default.
- Avoid downloading or bundling images without checking their license and redistribution terms.
- Prefer optimized images at useful display resolutions.

## Proposed layout

```text
assets/
└── wallpapers/
    ├── catppuccin/
    ├── hyprland-plus/
    ├── matrix/
    ├── monochrome/
    ├── redblack/
    └── spiderman/
```

This is a planned layout. The wallpaper selector and metadata format will be added with the theme-engine migration.
