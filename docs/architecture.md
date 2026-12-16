# Architecture

## Project model

HYPRSETUPS is a single Hyprland setup with multiple selectable themes. Themes are data and assets applied to shared application configuration—not six independent desktop installations.

## Main components

- **Theme selector:** presents available themes and asks the switcher to apply the selected theme.
- **Theme definitions:** metadata and palette values for each theme.
- **Generator:** converts the active palette into application-specific configuration.
- **Switcher:** coordinates generation, links/copies generated files into place, reloads supported desktop components, and persists the selected theme.
- **Templates:** application-specific output templates. Keep these shared wherever possible.
- **Assets:** wallpapers and theme-specific visual resources.

## Theme switching lifecycle

1. Validate the selected theme ID.
2. Load and validate its metadata and palette.
3. Generate derived configuration into a staging location.
4. Back up destination files before replacing them.
5. Apply generated files and managed symlinks.
6. Reload only components that can safely reload.
7. Leave running GUI applications alone when they need a restart.
8. Persist the selected theme only after successful application.
9. Log failures and provide a recovery path.

Switching should be safe to repeat. A failed generation or validation step must not leave the desktop half-switched.

## Application integration classes

Document each integration as one of:

- **Live:** applied without restarting the application.
- **Next launch:** generated/applied now, visible after the app is restarted normally.
- **Manual:** requires a user setting or action.
- **Unsupported:** no reliable integration is currently provided.

Never claim that an application is themed merely because its window decoration changed.

## Design constraints

- Arch Linux + Hyprland is the initial target.
- Optional applications must not be hard dependencies.
- Avoid unnecessary background daemons and watchers.
- Keep generated files distinguishable from user-owned files.
- Preserve unrelated application settings when merging configuration.
- Do not hard-code personal profile IDs, home paths, caches, or machine-specific state.
- Keep rollback and detach behavior documented and testable.
