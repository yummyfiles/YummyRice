#!/usr/bin/env bash
# Shared helpers for switch-rice / rofi-rices / current-rice / list-rices.
# Deliberately small: a fixed file table, no database, no daemon.

RICE_ROOT="$HOME/.config/rices"
STATE_DIR="$HOME/.local/state/rice"
STATE_FILE="$STATE_DIR/current"
BACKUP_DIR="$STATE_DIR/backup"

# rice-relative source  ->  active path relative to ~/.config
# Entries whose source a given rice does not have are skipped, so optional
# extras (generated per-theme files) need no special casing.
RICE_FILES=(
	"hypr/hyprland.lua:hypr/hyprland.lua"
	"hypr/hyprpaper.conf:hypr/hyprpaper.conf"
	"hyprlock/hyprlock.conf:hypr/hyprlock.conf"
	"hyprlock/hyprlock.conf:hyprlock/hyprlock.conf"
	"waybar/config.jsonc:waybar/config.jsonc"
	"waybar/style.css:waybar/style.css"
	"rofi/notification-center.rasi:rofi/notification-center.rasi"
	"fastfetch/config.jsonc:fastfetch/config.jsonc"
	"kitty/kitty.conf:kitty/kitty.conf"
	"rofi/config.rasi:rofi/config.rasi"
	"mako/config:mako/config"
	"gtk/settings.ini:gtk-3.0/settings.ini"
	"gtk/settings.ini:gtk-4.0/settings.ini"
	"gtk/gtk.css:gtk-3.0/gtk.css"
	"gtk/gtk.css:gtk-4.0/gtk.css"
	"xsettingsd/xsettingsd.conf:xsettingsd/xsettingsd.conf"
	"qt5ct/qt5ct.conf:qt5ct/qt5ct.conf"
	"qt6ct/qt6ct.conf:qt6ct/qt6ct.conf"
	"qt5ct/colors/yummy-current.conf:qt5ct/colors/yummy-current.conf"
	"qt6ct/colors/yummy-current.conf:qt6ct/colors/yummy-current.conf"
	"kvantum/kvantum.kvconfig:Kvantum/kvantum.kvconfig"
	"btop/theme.theme:btop/themes/yummy-current.theme"
	"cava/config:cava/config"
)

c_ok()   { printf '\033[32m%s\033[0m\n' "$*"; }
c_bad()  { printf '\033[31m%s\033[0m\n' "$*"; }
c_dim()  { printf '\033[2m%s\033[0m\n' "$*"; }
c_warn() { printf '\033[33m%s\033[0m\n' "$*"; }
die()    { c_bad "error: $*" >&2; exit 1; }

list_rice_names() {
	local d
	for d in "$RICE_ROOT"/*/; do
		[ -d "$d" ] || continue
		[ -f "$d/hypr/hyprland.lua" ] || continue
		basename "$d"
	done
}

require_rice() {
	local name="$1" found=0 d
	[ -n "$name" ] || die "no rice name given"
	for d in "$RICE_ROOT"/*/; do
		[ -d "$d" ] || continue
		[ "$(basename "$d")" = "$name" ] && found=1
	done
	[ "$found" = 1 ] || die "unknown rice '$name' (try: list-rices)"
	printf '%s' "$name"
}

current_rice() {
	[ -f "$STATE_FILE" ] || return 0
	cat "$STATE_FILE"
}

# --- validation ------------------------------------------------------------
# Each check must be cheap and must not leave anything running.
validate_rice() {
	local name="$1" bad=0
	local dir="$RICE_ROOT/$name"

	[ -f "$dir/hypr/hyprland.lua" ] || { c_bad "  missing hypr/hyprland.lua"; bad=1; }
	[ -f "$dir/waybar/config.jsonc" ] || { c_bad "  missing waybar/config.jsonc"; bad=1; }
	[ -f "$dir/waybar/style.css" ] || { c_bad "  missing waybar/style.css"; bad=1; }
	[ -f "$dir/kitty/kitty.conf" ] || { c_bad "  missing kitty/kitty.conf"; bad=1; }
	[ -f "$dir/rofi/config.rasi" ] || { c_bad "  missing rofi/config.rasi"; bad=1; }
	[ -f "$dir/rofi/notification-center.rasi" ] || { c_bad "  missing rofi/notification-center.rasi"; bad=1; }
	[ -f "$dir/fastfetch/config.jsonc" ] || { c_bad "  missing fastfetch/config.jsonc"; bad=1; }
	[ -f "$dir/mako/config" ] || { c_bad "  missing mako/config"; bad=1; }
	[ -f "$dir/wallpaper/wallpaper.png" ] || { c_bad "  missing wallpaper/wallpaper.png"; bad=1; }
	[ "$bad" = 0 ] || return 1

	if command -v luac >/dev/null 2>&1; then
		luac -p "$dir/hypr/hyprland.lua" 2>/dev/null \
			|| { c_bad "  hyprland.lua: luac syntax error"; bad=1; }
	fi

	# strip // comments, then require valid JSON
	if command -v python3 >/dev/null 2>&1; then
		if ! python3 -c '
import json, re, sys
src = re.sub(r"^\s*//.*$", "", open(sys.argv[1]).read(), flags=re.M)
json.loads(src)
' "$dir/waybar/config.jsonc" 2>/dev/null; then
			c_bad "  waybar/config.jsonc: invalid JSON"
			bad=1
		fi
	fi

	if command -v rofi >/dev/null 2>&1; then
		local rofi_cfg
		for rofi_cfg in "$dir/rofi/config.rasi" "$dir/rofi/notification-center.rasi"; do
			if ! timeout 8 rofi -dump-theme -theme "$rofi_cfg" >/dev/null 2>&1; then
				c_bad "  ${rofi_cfg#"$dir/"}: parse error"
				bad=1
			fi
		done
	fi

	if command -v fastfetch >/dev/null 2>&1; then
		fastfetch --config "$dir/fastfetch/config.jsonc" --pipe >/dev/null 2>&1 \
			|| { c_bad "  fastfetch/config.jsonc: invalid Fastfetch configuration"; bad=1; }
	else
		c_warn "  fastfetch is not installed; skipping Fastfetch config validation"
	fi

	return "$bad"
}

# --- linking ---------------------------------------------------------------
# First takeover of a path stashes whatever was there, once, and never again.
backup_once() {
	local dest="$1"
	[ -e "$dest" ] || [ -L "$dest" ] || return 0
	# already ours -> nothing to preserve
	[ -L "$dest" ] && case "$(readlink "$dest")" in
		"$RICE_ROOT"/*) return 0 ;;
	esac
	local stash="$BACKUP_DIR/${dest#"$HOME/.config/"}"
	[ -e "$stash" ] && return 0
	mkdir -p "$(dirname "$stash")"
	cp -P "$dest" "$stash"
	c_dim "  stashed $dest -> ${stash/#$HOME/\~}"
}

link_one() {
	local src="$1" dest="$2" tmp
	backup_once "$dest"
	mkdir -p "$(dirname "$dest")"
	tmp="$dest.rice-tmp.$$"
	ln -sfn "$src" "$tmp" && mv -Tf "$tmp" "$dest"
}

unlink_one() {
	local dest="$1"
	[ -L "$dest" ] && case "$(readlink "$dest")" in
		"$RICE_ROOT"/*) rm -f "$dest" ;;
	esac
	# put the stashed original back, if we ever took it over
	local stash="$BACKUP_DIR/${dest#"$HOME/.config/"}"
	if [ -e "$stash" ]; then
		mkdir -p "$(dirname "$dest")"
		cp -P "$stash" "$dest"
		c_dim "  restored original $dest"
	fi
}

apply_extra_files() {
	local name="${1:-}"
	local dir="$RICE_ROOT/$name"
	[ -n "$name" ] || return 0
	# gtkrc-2.0 is a dotfile in $HOME (not under ~/.config) - handle explicitly/safely.
	if [ -f "$dir/gtk/gtkrc-2.0" ]; then
		local gstash="$BACKUP_DIR/home-dot/gtkrc-2.0"
		if [ -f "$HOME/.gtkrc-2.0" ] && [ ! -e "$gstash" ]; then
			mkdir -p "$(dirname "$gstash")"; cp -f "$HOME/.gtkrc-2.0" "$gstash"
			c_dim "  stashed ~/.gtkrc-2.0"
		fi
		local tmp="$HOME/.gtkrc-2.0.rice-tmp.$$"
		cp -f "$dir/gtk/gtkrc-2.0" "$tmp" && mv -f "$tmp" "$HOME/.gtkrc-2.0"
	fi
	# VS Code settings: merge theme keys only, never overwrite unrelated user settings.
	if [ -f "$dir/vscode/settings.json" ] && command -v python3 >/dev/null 2>&1; then
		mkdir -p "$HOME/.config/Code/User"
		local vsc="$HOME/.config/Code/User/settings.json"
		if [ -f "$vsc" ] && [ ! -f "$BACKUP_DIR/vscode-settings.json" ]; then
			mkdir -p "$BACKUP_DIR"; cp -f "$vsc" "$BACKUP_DIR/vscode-settings.json"
			c_dim "  stashed VS Code settings.json"
		fi
		python3 - "$dir/vscode/settings.json" "$vsc" <<'PYVSC'
import json,sys,os
src=json.load(open(sys.argv[1]))
dstp=sys.argv[2]
dst={}
if os.path.exists(dstp):
    try: dst=json.load(open(dstp))
    except: dst={}
# merge color customizations shallowly
if isinstance(dst.get('workbench.colorCustomizations'), dict) and isinstance(src.get('workbench.colorCustomizations'), dict):
    merged=dict(dst['workbench.colorCustomizations']); merged.update(src['workbench.colorCustomizations']); src['workbench.colorCustomizations']=merged
dst.update(src)
tmp=dstp+'.tmp'
open(tmp,'w').write(json.dumps(dst,indent=2,ensure_ascii=False)+'\n')
os.replace(tmp,dstp)
PYVSC
	fi
	# btop: merge only color_theme into existing config (don't clobber user prefs).
	# btop theme is linked by RICE_FILES into ~/.config/btop/themes/yummy-current.theme
	if [ -f "$dir/btop/theme.theme" ]; then
		local bconf="$HOME/.config/btop/btop.conf"
		mkdir -p "$HOME/.config/btop"
		if [ -f "$bconf" ]; then
			if grep -q '^color_theme = ' "$bconf"; then
				sed -i 's/^color_theme = .*/color_theme = "yummy-current"/' "$bconf"
			else
				printf '\ncolor_theme = "yummy-current"\n' >> "$bconf"
			fi
		else
			printf 'color_theme = "yummy-current"\ntheme_background = False\ntruecolor = True\n' > "$bconf"
		fi
	fi
	# Firefox userChrome: optional, requires toolkit.legacyUserProfileCustomizations.stylesheets=true.
	# We only write into an existing profile's chrome/ folder (no profile creation) and back up once.
	if [ -f "$dir/firefox/userChrome.css" ]; then
		local ffroot="$HOME/.config/mozilla/firefox"
		[ -d "$ffroot" ] || ffroot="$HOME/.mozilla/firefox"
		if [ -d "$ffroot" ]; then
			local profile
			# The [Install...] section's Default= names the profile Firefox actually opens.
			profile=$(awk -F= '/^\[Install/{ini=1;next} /^\[/{ini=0} ini && /^Default=/{sub(/\r$/,"",$2); print $2; exit}' "$ffroot/profiles.ini" 2>/dev/null || true)
			# fallbacks: default-release dir, then first Path=
			([ -n "$profile" ] && [ -d "$ffroot/$profile" ]) || profile=$(ls -1 "$ffroot" 2>/dev/null | grep 'default-release' | head -1 || true)
			([ -n "$profile" ] && [ -d "$ffroot/$profile" ]) || profile=$(awk -F= '/^Path=/{sub(/\r$/,"",$2); print $2; exit}' "$ffroot/profiles.ini" 2>/dev/null || true)
			if [ -n "$profile" ] && [ -d "$ffroot/$profile" ]; then
				local chromedir="$ffroot/$profile/chrome"
				mkdir -p "$chromedir"
				if [ -f "$chromedir/userChrome.css" ] && [ ! -f "$BACKUP_DIR/firefox-userChrome.css" ]; then
					mkdir -p "$BACKUP_DIR"; cp -f "$chromedir/userChrome.css" "$BACKUP_DIR/firefox-userChrome.css" 2>/dev/null || true
					c_dim "  stashed firefox userChrome.css"
				fi
				cp -f "$dir/firefox/userChrome.css" "$chromedir/userChrome.css" 2>/dev/null || true
				[ -f "$dir/firefox/userContent.css" ] && cp -f "$dir/firefox/userContent.css" "$chromedir/userContent.css" 2>/dev/null || true
				# Themed startpage (palette only; keeps same layout/content)
				if [ -f "$dir/firefox/startpage.html" ]; then
					cp -f "$dir/firefox/startpage.html" "$HOME/.config/firefox-startpage/startpage.html" 2>/dev/null || true
					cp -f "$dir/firefox/startpage.html" "$HOME/.config/firefox-startpage/startpage-ext/newtab.html" 2>/dev/null || true
				fi

				# user.js: enable userChrome and set startup homepage to local startpage (newtab handled by extension)
				local userjs="$ffroot/$profile/user.js"
				local tmp="$userjs.yummy-tmp"
				if [ -f "$userjs" ]; then
					grep -vE 'toolkit\.legacyUserProfileCustomizations\.stylesheets|yummyfiles managed prefs|browser\.startup\.homepage|browser\.startup\.page' "$userjs" > "$tmp" 2>/dev/null || cp -f "$userjs" "$tmp"
				else
					: > "$tmp"
				fi
				cat >> "$tmp" <<'PREFS'
// yummyfiles managed prefs
user_pref("toolkit.legacyUserProfileCustomizations.stylesheets", true);
user_pref("browser.startup.homepage", "about:blank");
user_pref("browser.startup.page", 1);
PREFS
				mv -f "$tmp" "$userjs"
			fi
		fi
	fi
	# Spicetify: install/update a local 'Yummyfiles' theme and point config to it.
	if [ -f "$dir/spicetify/color.ini" ] && command -v spicetify >/dev/null 2>&1; then
		local spidir="$HOME/.config/spicetify/Themes/Yummyfiles"
		mkdir -p "$spidir"
		cp -f "$dir/spicetify/color.ini" "$spidir/color.ini" 2>/dev/null || true
		[ -f "$dir/spicetify/user.css" ] && cp -f "$dir/spicetify/user.css" "$spidir/user.css" 2>/dev/null || true
		spicetify config current_theme Yummyfiles color_scheme yummy >/dev/null 2>&1 || true
		(spicetify apply --no-restart >/tmp/spicetify-apply.log 2>&1 || true) &
		disown $! 2>/dev/null || true
	fi

	# Distinct rofi theme selector theme (Super+T uses this; app launcher uses rofi/config.rasi)
	if [ -f "$dir/rofi/theme-selector.rasi" ]; then
		mkdir -p "$HOME/.config/rofi"
		cp -f "$dir/rofi/theme-selector.rasi" "$HOME/.config/rofi/theme-selector.rasi"
	fi
	# Power menu rofi theme
	if [ -f "$dir/rofi/power-menu.rasi" ]; then
		mkdir -p "$HOME/.config/rofi"
		cp -f "$dir/rofi/power-menu.rasi" "$HOME/.config/rofi/power-menu.rasi"
	fi
}

apply_rice() {
	local name="$1" entry src dest
	for entry in "${RICE_FILES[@]}"; do
		src="${entry%%:*}"
		dest="$HOME/.config/${entry##*:}"
		if [ -f "$RICE_ROOT/$name/$src" ]; then
			link_one "$RICE_ROOT/$name/$src" "$dest"
		else
			# This rice has no such file. Drop any link a previous rice
			# left behind, otherwise e.g. catppuccin's gtk theme would
			# follow you into monochrome.
			unlink_one "$dest"
		fi
	done
	mkdir -p "$STATE_DIR"
	printf '%s\n' "$name" > "$STATE_FILE"
	# Non-core extras must never break the core switch.
	( apply_extra_files "$name" ) || c_warn "  some extra integrations failed (core theme applied)"
}

detach_rice() {
	local entry dest
	for entry in "${RICE_FILES[@]}"; do
		dest="$HOME/.config/${entry##*:}"
		unlink_one "$dest"
	done
	rm -f "$STATE_FILE"
}

# --- applying the change live ---------------------------------------------
# Only touches processes that read their config at startup.
apply_live() {
	local app
	if command -v hyprctl >/dev/null 2>&1; then
		# bounded: a wedged hyprctl must not hang the switch
		if timeout 5 hyprctl reload >/dev/null 2>&1; then
			c_dim "  hyprland reloaded"
		else
			c_warn "  hyprctl reload failed -- run 'hyprctl reload' by hand"
		fi
	fi

	# On a switch BOTH the outgoing and the incoming config fire their
	# startup lines, and their `pkill; sleep; start` pairs interleave so the
	# second pkill lands before the first start -> two copies survive.
	# Normalise to exactly one instance of each instead.
	sleep 0.6
	for app in waybar mako hyprpaper; do
		pkill -x "$app" 2>/dev/null || true
	done
	sleep 0.4
	# Fully detach daemons so they never hold the caller's stdio open.
	if [ -f "$HOME/.config/waybar/config.jsonc" ]; then
		nohup waybar >/dev/null 2>&1 </dev/null & disown $! 2>/dev/null || true
	fi
	if [ -f "$HOME/.config/mako/config" ]; then
		nohup mako >/dev/null 2>&1 </dev/null & disown $! 2>/dev/null || true
	fi
	if [ -f "$HOME/.config/hypr/hyprpaper.conf" ]; then
		nohup hyprpaper >/dev/null 2>&1 </dev/null & disown $! 2>/dev/null || true
	fi


	# GTK live reload (best-effort; apps that cache may need restart).
	if command -v gsettings >/dev/null 2>&1 && [ -f "$HOME/.config/gtk-3.0/settings.ini" ]; then
		local gtk_theme icon_theme font_name prefer_dark
		gtk_theme=$(awk -F= '/^gtk-theme-name=/{print $2; exit}' "$HOME/.config/gtk-3.0/settings.ini")
		icon_theme=$(awk -F= '/^gtk-icon-theme-name=/{print $2; exit}' "$HOME/.config/gtk-3.0/settings.ini")
		font_name=$(awk -F= '/^gtk-font-name=/{print $2; exit}' "$HOME/.config/gtk-3.0/settings.ini")
		prefer_dark=$(awk -F= '/^gtk-application-prefer-dark-theme=/{print $2; exit}' "$HOME/.config/gtk-3.0/settings.ini")
		[ -n "$gtk_theme" ] && gsettings set org.gnome.desktop.interface gtk-theme "$gtk_theme" >/dev/null 2>&1 || true
		[ -n "$icon_theme" ] && gsettings set org.gnome.desktop.interface icon-theme "$icon_theme" >/dev/null 2>&1 || true
		[ -n "$font_name" ] && gsettings set org.gnome.desktop.interface font-name "$font_name" >/dev/null 2>&1 || true
		if [ "$prefer_dark" = "1" ] || [ "$prefer_dark" = "true" ]; then
			gsettings set org.gnome.desktop.interface color-scheme 'prefer-dark' >/dev/null 2>&1 || true
		else
			gsettings set org.gnome.desktop.interface color-scheme 'default' >/dev/null 2>&1 || true
		fi
	fi
	# xsettingsd (XWayland/GTK2) reload if running
	if pgrep -x xsettingsd >/dev/null 2>&1; then
		pkill -HUP -x xsettingsd >/dev/null 2>&1 || true
	fi
	return 0
}
