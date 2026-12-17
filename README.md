# YummyRice

my desktop. my themes. my configs.

YummyRice is my collection of Hyprland setups and the theme system I'm building to bring them together.

The idea is pretty simple: pick a theme, switch your desktop, and have everything match without manually changing a bunch of config files.

## // THE THEMES

![Hyprland+](assets/hyprland-plus.svg)

![Catppuccin](assets/catppuccin.svg)

![RedBlack](assets/redblack.svg)

![Matrix](assets/matrix.svg)

![Spider-Man](assets/spiderman.svg)

![Monochrome](assets/monochrome.svg)

| Theme | Style |
| ----- | ----- |
| **Hyprland+** | dark slate · cyan/blue · modern |
| **Catppuccin** | Mocha · soft colors · minimal |
| **RedBlack** | pure black · white · red accents |
| **Matrix** | black · Matrix green · terminal |
| **Spider-Man** | dark navy · red/blue · cinematic |
| **Monochrome** | black and white · typography-focused |
| **Black Glass** | pure black · white · translucent glass · soft blur |

Black Glass started as a look I was making for VS Code and Android Studio. Then I thought: why not bring that same style to the whole desktop?

It's built around pure black, crisp white, translucent surfaces, and soft blur. No random gradients or extra visual clutter.

## // THE THEME SYSTEM

I'm moving the project toward one shared theme system instead of maintaining six completely separate desktops.

The goal is to have one theme selector and a shared palette that can generate or update the configs used by different parts of the desktop.

That includes things like:

- Hyprland
- Waybar
- Rofi
- Kitty
- Mako
- GTK and Qt apps
- Firefox
- VS Code
- Spotify
- other app-specific configs

Not every app supports live theme changes. Where an app supports it, YummyRice should update it without making me close and reopen everything. Where it doesn't, it should be clear about what needs a restart.

## // HOW I GOT HERE

I used to look at r/unixporn setups and wonder how people were doing all of this. One script would switch the entire theme, change the wallpaper, update app colors, reload the desktop, open custom Rofi menus, and somehow make a bunch of different apps look like they belonged together.

I was so fckn confused about how they pulled it off. I thought there had to be some secret to it. Then I started digging into how the pieces actually worked and figured it out: shared palettes, generated configs, app-specific integrations, reload commands, and scripts tying everything together.

So instead of just wondering how they did it, I started building my own version. That's what YummyRice is turning into.

## // HOW IT WORKS

The theme system is being built around a few parts:

- **Themes** — palettes, assets, and theme-specific settings.
- **Generator** — creates the config files an app needs.
- **Switcher** — applies the selected theme.
- **Reload handlers** — tell supported apps to pick up the changes.
- **Backups** — keep existing user configs safe when they're replaced or linked.

The exact implementation is still being brought into this repository. The current GitHub tree still contains the earlier rice collection, so it doesn't represent the full local theme engine yet.

## // REPO STATUS

This repo is being reorganized around the unified theme system.

The existing theme folders and assets are part of the original collection. The newer switcher, generator, application integrations, and live-reload work are being migrated and documented as they become ready.

I'm keeping the project readable and easy to modify. No giant framework just for the sake of having one.

## // DESIGN PHILOSOPHY

- keep it clean
- make themes feel consistent across apps
- use normal configs wherever possible
- don't overwrite user settings without backing them up
- don't restart apps when a proper live reload is available
- keep scripts readable
- don't add dependencies just because
- make it easy to change things

Basically, choose a theme and make the whole desktop feel like one setup.

---

**made by [yummyfiles](https://github.com/yummyfiles)**
