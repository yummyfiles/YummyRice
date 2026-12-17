-- blackglass :: minimalist black glass, blur, subtle borders
hl.config({
    general = {
        gaps_in = 4,
        gaps_out = 10,
        border_size = 1,
        layout = "dwindle",
        resize_on_border = false,
        allow_tearing = false,
        ["col.active_border"] = "rgba(ffffff40)",
        ["col.inactive_border"] = "rgba(ffffff12)",
    },
    decoration = {
        rounding = 14,
        active_opacity = 0.92,
        inactive_opacity = 0.82,
        blur = { enabled = true, size = 8, passes = 3, new_optimizations = true, vibrancy = 0.15, noise = 0.02, contrast = 1.0, brightness = 0.9 },
        shadow = { enabled = true, range = 20, render_power = 3, color = "rgba(00000088)" },
    },
    animations = {
        enabled = true,
        bezier = {
            "glass, 0.22, 1, 0.36, 1",
            "glassfade, 0.2, 0.8, 0.2, 1",
        },
        animation = {
            "windows, 1, 4, glass, slide",
            "windowsOut, 1, 3, glassfade, slide",
            "fade, 1, 4, glassfade",
            "workspaces, 1, 3, glass, fade",
            "border, 1, 4, default",
        },
    },
    dwindle = { preserve_split = true },
    master = { new_status = "master" },
    misc = {
        force_default_wallpaper = 0,
        disable_hyprland_logo = true,
        disable_splash_rendering = true,
        background_color = "rgb(000000)",
    },
    input = {
        kb_layout = "us,ara",
        kb_options = "grp:alt_shift_toggle",
        follow_mouse = 1,
        sensitivity = 0,
        touchpad = { natural_scroll = false },
    },
})

hl.on("hyprland.start", function()
    hl.exec_cmd("waybar &")
    hl.exec_cmd("mako &")
    hl.exec_cmd("hyprpaper &")
end)

local mainMod = "SUPER"
local terminal = "kitty"
local fileManager = "thunar"
local menu = "rofi -show drun"

hl.bind(mainMod .. " + Q", hl.dsp.exec_cmd(terminal))
hl.bind(mainMod .. " + C", hl.dsp.window.close())
hl.bind(mainMod .. " + M", hl.dsp.exit())
hl.bind(mainMod .. " + E", hl.dsp.exec_cmd(fileManager))
hl.bind(mainMod .. " + V", hl.dsp.window.float({ action = "toggle" }))
hl.bind(mainMod .. " + R", hl.dsp.exec_cmd(menu))
hl.bind(mainMod .. " + P", hl.dsp.window.pseudo())
hl.bind(mainMod .. " + J", hl.dsp.layout("togglesplit"))
hl.bind(mainMod .. " + B", hl.dsp.exec_cmd("xdg-open about:blank"))
hl.bind(mainMod .. " + SHIFT + L", hl.dsp.exec_cmd("hyprlock"))
hl.bind(mainMod .. " + SHIFT + R", hl.dsp.exec_cmd("~/.config/scripts/rofi-rices"))
hl.bind(mainMod .. " + T", hl.dsp.exec_cmd("theme-select"))
hl.bind(mainMod .. " + N", hl.dsp.exec_cmd("notification-center"))
hl.bind(mainMod .. " + S", hl.dsp.exec_cmd([[bash -c 'g=$(slurp) || exit 0; grim -g "$g" - | wl-copy']]))
hl.bind("Print", hl.dsp.exec_cmd([[bash -c 'g=$(slurp) || exit 0; grim -g "$g" - | wl-copy']]))

hl.bind(mainMod .. " + left", hl.dsp.focus({ direction = "left" }))
hl.bind(mainMod .. " + right", hl.dsp.focus({ direction = "right" }))
hl.bind(mainMod .. " + up", hl.dsp.focus({ direction = "up" }))
hl.bind(mainMod .. " + down", hl.dsp.focus({ direction = "down" }))

hl.bind(mainMod .. " + mouse:272", hl.dsp.window.drag(), { mouse = true })
hl.bind(mainMod .. " + mouse:273", hl.dsp.window.resize(), { mouse = true })

for i = 1, 10 do
    local key = tostring(i % 10)
    hl.bind(mainMod .. " + " .. key, hl.dsp.focus({ workspace = i }))
    hl.bind(mainMod .. " + SHIFT + " .. key, hl.dsp.window.move({ workspace = i }))
end

hl.bind(mainMod .. " + mouse_down", hl.dsp.focus({ workspace = "e+1" }))
hl.bind(mainMod .. " + mouse_up", hl.dsp.focus({ workspace = "e-1" }))

hl.bind("XF86AudioRaiseVolume", hl.dsp.exec_cmd("wpctl set-volume -l 1 @DEFAULT_AUDIO_SINK@ 5%+"), { repeating = true })
hl.bind("XF86AudioLowerVolume", hl.dsp.exec_cmd("wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-"), { repeating = true })
hl.bind("XF86AudioMute", hl.dsp.exec_cmd("wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle"), { repeating = true })
hl.bind("XF86AudioMicMute", hl.dsp.exec_cmd("wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle"), { repeating = true })
hl.bind("XF86MonBrightnessUp", hl.dsp.exec_cmd("brightnessctl -e4 -n2 set 5%+"), { repeating = true })
hl.bind("XF86MonBrightnessDown", hl.dsp.exec_cmd("brightnessctl -e4 -n2 set 5%-"), { repeating = true })

hl.bind("XF86AudioNext", hl.dsp.exec_cmd("playerctl next"), { locked = true })
hl.bind("XF86AudioPause", hl.dsp.exec_cmd("playerctl play-pause"), { locked = true })
hl.bind("XF86AudioPlay", hl.dsp.exec_cmd("playerctl play-pause"), { locked = true })
hl.bind("XF86AudioPrev", hl.dsp.exec_cmd("playerctl previous"), { locked = true })

hl.window_rule({
    name = "suppress-maximize-events",
    match = { class = ".*" },
    suppress_event = "maximize",
})
hl.window_rule({
    name = "fix-xwayland-drags",
    match = { class = "^$", title = "^$", xwayland = true, fullscreen = false },
    no_focus = true,
})
hl.window_rule({
    name = "move-hyprland-run",
    match = { class = "hyprland-run" },
    move = "20 monitor_h-120",
    float = true,
})
hl.layer_rule({
    name = "waybar-glass-blur",
    match = { namespace = "waybar" },
    blur = true,
    blur_popups = true,
    ignore_alpha = 0.25,
})
hl.window_rule({
    name = "spotify-glass",
    match = { class = "Spotify" },
    opacity = "0.82 override 0.78 override",
    no_blur = false,
    opaque = false,
    rounding = 14,
})
