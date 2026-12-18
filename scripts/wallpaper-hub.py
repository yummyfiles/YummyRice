#!/usr/bin/env python3
"""Theme-aware wallpaper library and GTK browser for YummyRice."""

import json
import os
import pathlib
import random
import re
import shutil
import subprocess
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import uuid


HOME = pathlib.Path.home()
CONFIG_HOME = pathlib.Path(os.environ.get("XDG_CONFIG_HOME", HOME / ".config"))
DATA_HOME = pathlib.Path(os.environ.get("XDG_DATA_HOME", HOME / ".local/share"))
STATE_HOME = pathlib.Path(os.environ.get("XDG_STATE_HOME", HOME / ".local/state"))
RICE_ROOT = CONFIG_HOME / "rices"
PALETTE_ROOT = CONFIG_HOME / "yummyfiles/themes"
STATE_FILE = CONFIG_HOME / "yummyfiles/wallpaper-hub.json"
LIBRARY_ROOT = DATA_HOME / "yummyrice/wallpapers"
VALID_STATUSES = {"redistributable", "download-only", "personal-only", "unknown"}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}
MAX_IMAGE_BYTES = 50 * 1024 * 1024
MAX_IMAGE_PIXELS = 200_000_000


class WallpaperError(Exception):
    """A user-correctable wallpaper metadata or file error."""


def _read_state(path=STATE_FILE):
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {"version": 1, "assignments": {}, "favorites": [], "entries": []}
    except (OSError, json.JSONDecodeError) as error:
        raise WallpaperError(f"Cannot read wallpaper library state: {error}") from error
    if not isinstance(state, dict) or state.get("version") != 1:
        raise WallpaperError(f"Unsupported wallpaper library state: {path}")
    for key, expected in (("assignments", dict), ("favorites", list), ("entries", list)):
        if not isinstance(state.get(key), expected):
            raise WallpaperError(f"Invalid {key} in wallpaper library state: {path}")
    return state


def _write_state(state, path=STATE_FILE):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=path.parent, prefix=".wallpaper-hub-", delete=False
        ) as handle:
            json.dump(state, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
            temp_path = pathlib.Path(handle.name)
        os.chmod(temp_path, 0o600)
        temp_path.replace(path)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def validate_metadata(entry):
    required = (
        "id", "name", "creator", "source_url", "license_name", "license_url",
        "redistribution_status", "theme", "local_file",
    )
    if not isinstance(entry, dict):
        raise WallpaperError("Wallpaper metadata must be an object.")
    missing = [key for key in required if key not in entry]
    if missing:
        raise WallpaperError(f"Wallpaper metadata is missing: {', '.join(missing)}")
    for key in required:
        value = entry[key]
        if not isinstance(value, str):
            raise WallpaperError(f"Wallpaper metadata field {key} must be text.")
    if not entry["id"].strip() or not entry["name"].strip():
        raise WallpaperError("Wallpaper ID and name cannot be empty.")
    if entry["redistribution_status"] not in VALID_STATUSES:
        raise WallpaperError("Wallpaper redistribution status is not recognized.")
    if (
        entry["redistribution_status"] == "redistributable"
        and (not entry["license_name"].strip() or entry["license_name"].casefold() == "unknown")
    ):
        raise WallpaperError("Redistributable status requires a named license.")
    for field in ("source_url", "license_url"):
        value = entry[field]
        if value:
            parsed = urllib.parse.urlparse(value)
            if parsed.scheme not in ("http", "https") or not parsed.netloc:
                raise WallpaperError(f"{field} must be an HTTP(S) URL or empty.")
    return entry


def _image_info(path):
    path = pathlib.Path(path)
    if not path.is_file():
        raise WallpaperError(f"Image file does not exist: {path}")
    if path.stat().st_size > MAX_IMAGE_BYTES:
        raise WallpaperError("Image is larger than the 50 MiB limit.")
    try:
        import gi
        gi.require_version("GdkPixbuf", "2.0")
        from gi.repository import GdkPixbuf, GLib
    except (ImportError, ValueError) as error:
        raise WallpaperError("GTK image support (python-gobject) is required to verify images.") from error
    try:
        image_format, width, height = GdkPixbuf.Pixbuf.get_file_info(str(path))
        if image_format is None:
            raise WallpaperError(f"File is not a supported, readable image: {path}")
        if width < 1 or height < 1 or width * height > MAX_IMAGE_PIXELS:
            raise WallpaperError("Image dimensions are invalid or too large.")
        pixbuf = GdkPixbuf.Pixbuf.new_from_file(str(path))
    except (GLib.Error, OSError, TypeError) as error:
        raise WallpaperError(f"File is not a supported, readable image: {path}") from error
    width, height = pixbuf.get_width(), pixbuf.get_height()
    return image_format.get_name(), width, height


def _theme_names(rice_root=RICE_ROOT):
    if not rice_root.is_dir():
        return []
    return sorted(
        path.name for path in rice_root.iterdir()
        if path.is_dir() and (path / "hypr/hyprland.lua").is_file()
    )


def _theme_defaults(state, rice_root=RICE_ROOT):
    entries = []
    for theme in _theme_names(rice_root):
        default_file = rice_root / theme / "wallpaper/wallpaper.png"
        palette_path = PALETTE_ROOT / theme / "theme.json"
        try:
            palette = json.loads(palette_path.read_text(encoding="utf-8"))
            theme_name = palette.get("name", theme.replace("-", " ").title())
        except (OSError, json.JSONDecodeError):
            theme_name = theme.replace("-", " ").title()
        entries.append({
            "id": f"theme-default-{theme}",
            "name": f"{theme_name} default",
            "creator": "",
            "source_url": "",
            "license_name": "Unknown",
            "license_url": "",
            "redistribution_status": "unknown",
            "theme": theme,
            "local_file": str(default_file),
        })
    return entries


def list_wallpapers(state=None, rice_root=RICE_ROOT):
    state = state or _read_state()
    entries = _theme_defaults(state, rice_root)
    entries.extend(state["entries"])
    seen = set()
    result = []
    for entry in entries:
        validate_metadata(entry)
        if entry["id"] in seen:
            raise WallpaperError(f"Duplicate wallpaper ID: {entry['id']}")
        seen.add(entry["id"])
        result.append(entry)
    return result


def import_wallpaper(path, metadata=None, state=None, state_path=STATE_FILE):
    path = pathlib.Path(path).expanduser().resolve(strict=True)
    _image_info(path)
    metadata = metadata or {}
    entry = {
        "id": f"local-{uuid.uuid4().hex}",
        "name": metadata.get("name") or path.stem,
        "creator": metadata.get("creator", ""),
        "source_url": metadata.get("source_url", ""),
        "license_name": metadata.get("license_name", "Unknown"),
        "license_url": metadata.get("license_url", ""),
        "redistribution_status": metadata.get("redistribution_status", "unknown"),
        "theme": metadata.get("theme", ""),
        "local_file": str(path),
    }
    validate_metadata(entry)
    state = state or _read_state(state_path)
    state["entries"].append(entry)
    _write_state(state, state_path)
    return entry


def register_source(metadata, state=None, state_path=STATE_FILE):
    entry = {
        "id": f"source-{uuid.uuid4().hex}",
        "name": metadata.get("name", ""),
        "creator": metadata.get("creator", ""),
        "source_url": metadata.get("source_url", ""),
        "license_name": metadata.get("license_name", "Unknown"),
        "license_url": metadata.get("license_url", ""),
        "redistribution_status": metadata.get("redistribution_status", "unknown"),
        "theme": metadata.get("theme", ""),
        "local_file": "",
    }
    validate_metadata(entry)
    if entry["redistribution_status"] == "download-only" and not entry["source_url"]:
        raise WallpaperError("A download-only wallpaper needs its original source URL.")
    state = state or _read_state(state_path)
    state["entries"].append(entry)
    _write_state(state, state_path)
    return entry


def _image_extension(format_name):
    extensions = {
        "png": ".png", "jpeg": ".jpg", "webp": ".webp",
        "bmp": ".bmp", "gif": ".gif",
    }
    extension = extensions.get(format_name.lower())
    if not extension:
        raise WallpaperError(f"Unsupported downloaded image format: {format_name}")
    return extension


class _SameOriginRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        original = urllib.parse.urlparse(request.full_url)
        redirected = urllib.parse.urlparse(new_url)
        if original.scheme != redirected.scheme or original.netloc.lower() != redirected.netloc.lower():
            raise WallpaperError("Refusing a redirect away from the wallpaper's original source.")
        return super().redirect_request(request, response, code, message, headers, new_url)


def download_wallpaper(entry, state=None, state_path=STATE_FILE, library_root=LIBRARY_ROOT):
    validate_metadata(entry)
    if entry["redistribution_status"] not in ("download-only", "redistributable"):
        raise WallpaperError("This wallpaper is not marked as downloadable.")
    if not entry["source_url"]:
        raise WallpaperError("No original source URL is available for this wallpaper.")
    parsed = urllib.parse.urlparse(entry["source_url"])
    if parsed.scheme != "https":
        raise WallpaperError("Wallpaper downloads require the original HTTPS source URL.")
    request = urllib.request.Request(
        entry["source_url"], headers={"User-Agent": "YummyRice-WallpaperHub/1"}
    )
    try:
        opener = urllib.request.build_opener(_SameOriginRedirect())
        with opener.open(request, timeout=30) as response:
            content_length = response.headers.get("Content-Length")
            if content_length and int(content_length) > MAX_IMAGE_BYTES:
                raise WallpaperError("Image is larger than the 50 MiB limit.")
            library_root.mkdir(parents=True, exist_ok=True)
            temporary = library_root / f".download-{uuid.uuid4().hex}.part"
            total = 0
            try:
                with temporary.open("xb") as handle:
                    while True:
                        chunk = response.read(64 * 1024)
                        if not chunk:
                            break
                        total += len(chunk)
                        if total > MAX_IMAGE_BYTES:
                            raise WallpaperError("Image is larger than the 50 MiB limit.")
                        handle.write(chunk)
                format_name, _, _ = _image_info(temporary)
                extension = _image_extension(format_name)
                slug = re.sub(r"[^a-zA-Z0-9._-]+", "-", entry["name"]).strip("-.")[:48] or "wallpaper"
                while True:
                    destination = library_root / f"{slug}-{uuid.uuid4().hex[:8]}{extension}"
                    try:
                        descriptor = os.open(
                            destination, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600
                        )
                    except FileExistsError:
                        continue
                    os.close(descriptor)
                    break
                try:
                    temporary.replace(destination)
                except OSError:
                    destination.unlink(missing_ok=True)
                    raise
            finally:
                temporary.unlink(missing_ok=True)
    except WallpaperError:
        raise
    except (OSError, urllib.error.URLError, ValueError) as error:
        raise WallpaperError(f"Could not download from the original source: {error}") from error
    state = state or _read_state(state_path)
    for local_entry in state["entries"]:
        if local_entry["id"] == entry["id"]:
            local_entry["local_file"] = str(destination)
            break
    _write_state(state, state_path)
    return destination


def set_favorite(entry_id, favorite, state=None, state_path=STATE_FILE):
    state = state or _read_state(state_path)
    favorites = set(state["favorites"])
    if favorite:
        favorites.add(entry_id)
    else:
        favorites.discard(entry_id)
    state["favorites"] = sorted(favorites)
    _write_state(state, state_path)
    return state


def remove_entry(entry_id, state=None, state_path=STATE_FILE):
    state = state or _read_state(state_path)
    state["entries"] = [entry for entry in state["entries"] if entry["id"] != entry_id]
    state["favorites"] = [item for item in state["favorites"] if item != entry_id]
    _write_state(state, state_path)
    # Imported and downloaded files are intentionally left untouched.
    return state


def assign_wallpaper(theme, entry, state=None, state_path=STATE_FILE, rice_root=RICE_ROOT):
    if theme not in _theme_names(rice_root):
        raise WallpaperError(f"Unknown theme: {theme}")
    image_path = entry.get("local_file", "")
    if not image_path:
        raise WallpaperError("Download and verify this wallpaper before assigning it.")
    resolved = pathlib.Path(image_path).expanduser().resolve(strict=True)
    _image_info(resolved)
    state = state or _read_state(state_path)
    state["assignments"][theme] = str(resolved)
    _write_state(state, state_path)
    return state


def current_theme():
    state_file = STATE_HOME / "rice/current"
    try:
        theme = state_file.read_text(encoding="utf-8").strip()
    except OSError:
        theme = ""
    return theme if theme in _theme_names() else (_theme_names()[0] if _theme_names() else "")


def wallpaper_for_theme(theme, default_path):
    state_file = CONFIG_HOME / "yummyfiles/wallpaper-hub.json"
    try:
        state = json.loads(state_file.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return pathlib.Path(default_path)
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise WallpaperError(f"Cannot read wallpaper assignments: {error}") from error
    if not isinstance(state, dict):
        raise WallpaperError("Wallpaper assignment state must be a JSON object.")
    assignments = state.get("assignments", {})
    if not isinstance(assignments, dict):
        raise WallpaperError("Wallpaper assignments must be a JSON object.")
    assigned = assignments.get(theme)
    if not assigned:
        return pathlib.Path(default_path)
    if not isinstance(assigned, str) or any(ord(char) < 32 for char in assigned):
        raise WallpaperError(f"{theme} has an invalid wallpaper assignment.")
    path = pathlib.Path(assigned).expanduser()
    if not path.is_file():
        raise WallpaperError(f"{theme} assigned wallpaper is missing: {path}")
    return path.resolve()


def remove_assignment(theme, state=None, state_path=STATE_FILE):
    state = state or _read_state(state_path)
    state["assignments"].pop(theme, None)
    _write_state(state, state_path)
    return state


def open_hub():
    import gi
    gi.require_version("Gtk", "3.0")
    gi.require_version("Gdk", "3.0")
    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf, Gdk, GLib, Gtk

    state = _read_state()
    entries = list_wallpapers(state)
    active = current_theme()
    palette = {}
    try:
        palette_path = PALETTE_ROOT / active / "theme.json"
        palette = json.loads(palette_path.read_text(encoding="utf-8")).get("palette", {})
    except (OSError, json.JSONDecodeError):
        pass
    css = f"""
    window {{ background: {palette.get('bg', '#101014')}; color: {palette.get('text', '#eeeeee')}; }}
    .wallpaper-card {{ background: {palette.get('bg2', '#18181c')}; border: 1px solid {palette.get('border', '#333333')}; border-radius: 8px; padding: 8px; }}
    .wallpaper-card:hover, .wallpaper-card:selected {{ border-color: {palette.get('accent', '#8888ff')}; }}
    .wallpaper-muted {{ color: {palette.get('text2', '#aaaaaa')}; }}
    button {{ color: {palette.get('text', '#eeeeee')}; background: {palette.get('bg2', '#18181c')}; border-color: {palette.get('border', '#333333')}; }}
    """
    provider = Gtk.CssProvider()
    provider.load_from_data(css.encode("utf-8"))
    screen = Gdk.Screen.get_default()
    if screen:
        Gtk.StyleContext.add_provider_for_screen(
            screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )
    window = Gtk.Window(title="Wallpaper Hub")
    window.set_default_size(960, 640)
    window.set_position(Gtk.WindowPosition.CENTER)
    window.set_type_hint(Gdk.WindowTypeHint.DIALOG)
    window.set_skip_taskbar_hint(True)
    window.set_keep_above(True)
    outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    outer.set_border_width(14)
    window.add(outer)

    title_row = Gtk.Box(spacing=10)
    heading = Gtk.Label()
    heading.set_markup("<big><b>Wallpaper Hub</b></big>")
    heading.set_xalign(0)
    title_row.pack_start(heading, True, True, 0)
    active_label = Gtk.Label(label=f"Theme: {active or 'none'}")
    active_label.get_style_context().add_class("wallpaper-muted")
    title_row.pack_end(active_label, False, False, 0)
    outer.pack_start(title_row, False, False, 0)

    tools = Gtk.Box(spacing=8)
    search = Gtk.SearchEntry()
    search.set_placeholder_text("Search wallpapers")
    tools.pack_start(search, True, True, 0)
    filter_box = Gtk.ComboBoxText()
    filter_box.append_text("All licenses")
    filter_box.append_text("Favorites")
    for status in sorted(VALID_STATUSES):
        filter_box.append_text(status.replace("-", " ").title())
    filter_box.set_active(0)
    tools.pack_start(filter_box, False, False, 0)
    theme_filter = Gtk.ComboBoxText()
    theme_filter.append_text("All themes")
    for theme in _theme_names():
        theme_filter.append_text(theme)
    theme_filter.set_active(0)
    tools.pack_start(theme_filter, False, False, 0)
    outer.pack_start(tools, False, False, 0)

    content = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
    outer.pack_start(content, True, True, 0)
    scroll = Gtk.ScrolledWindow()
    scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    scroll.set_size_request(350, -1)
    listing = Gtk.ListBox()
    listing.set_selection_mode(Gtk.SelectionMode.SINGLE)
    listing.set_filter_func(lambda row: _row_visible(row, search, filter_box, theme_filter, state))
    scroll.add(listing)
    content.pack1(scroll, True, False)

    detail_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    detail_box.set_border_width(12)
    preview = Gtk.Image()
    preview.set_pixel_size(640)
    preview.set_hexpand(True)
    preview.set_vexpand(True)
    preview.set_halign(Gtk.Align.CENTER)
    preview.set_valign(Gtk.Align.CENTER)
    preview_frame = Gtk.Frame()
    preview_frame.add(preview)
    detail_box.pack_start(preview_frame, True, True, 0)
    detail_name = Gtk.Label()
    detail_name.set_markup("<big><b>Select a wallpaper</b></big>")
    detail_name.set_xalign(0)
    detail_box.pack_start(detail_name, False, False, 0)
    detail_info = Gtk.Label()
    detail_info.set_xalign(0)
    detail_info.set_line_wrap(True)
    detail_info.set_selectable(True)
    detail_box.pack_start(detail_info, False, False, 0)
    action_row = Gtk.FlowBox()
    action_row.set_selection_mode(Gtk.SelectionMode.NONE)
    action_row.set_max_children_per_line(4)
    detail_box.pack_start(action_row, False, False, 0)
    content.pack2(detail_box, True, False)

    theme_combo = Gtk.ComboBoxText()
    themes = _theme_names()
    for theme in themes:
        theme_combo.append_text(theme)
    if active in themes:
        theme_combo.set_active(themes.index(active))
    actions = {}
    for key, label in (
        ("apply", "Use for current theme"),
        ("assign", "Assign to selected theme"),
        ("random", "Random for current theme"),
        ("favorite", "Favorite"),
        ("source", "Open original source"),
        ("download", "Download from source"),
        ("import", "Import image"),
        ("add_source", "Add source entry"),
        ("remove", "Remove entry"),
    ):
        actions[key] = Gtk.Button(label=label)
    action_row.add(actions["apply"])
    action_row.add(actions["assign"])
    action_row.add(theme_combo)
    action_row.add(actions["random"])
    action_row.add(actions["favorite"])
    action_row.add(actions["source"])
    action_row.add(actions["download"])
    action_row.add(actions["import"])
    action_row.add(actions["add_source"])
    action_row.add(actions["remove"])
    status_label = Gtk.Label(
        label="License details are user-supplied. Unknown means no redistribution or automatic download."
    )
    status_label.set_xalign(0)
    status_label.set_line_wrap(True)
    outer.pack_start(status_label, False, False, 0)

    current = {"entry": None}

    def report_error(error):
        status_label.set_text(str(error))

    def refresh():
        nonlocal entries, state
        entries = list_wallpapers(state)
        for child in listing.get_children():
            listing.remove(child)
        for entry in entries:
            row = Gtk.ListBoxRow()
            row.entry = entry
            card = Gtk.Box(spacing=10)
            card.get_style_context().add_class("wallpaper-card")
            image = Gtk.Image()
            local_file = entry.get("local_file", "")
            if local_file and pathlib.Path(local_file).is_file():
                try:
                    image.set_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(local_file, 128, 72, True))
                except (OSError, ValueError, GLib.Error):
                    image.set_from_icon_name("image-missing", Gtk.IconSize.DIALOG)
            else:
                image.set_from_icon_name("image-missing", Gtk.IconSize.DIALOG)
            card.pack_start(image, False, False, 0)
            labels = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
            name_label = Gtk.Label(label=entry["name"])
            name_label.set_xalign(0)
            name_label.set_ellipsize(3)
            labels.pack_start(name_label, False, False, 0)
            subtitle = Gtk.Label(label=f"{entry['theme'] or 'Local'} · {entry['redistribution_status'].replace('-', ' ')}")
            subtitle.set_xalign(0)
            subtitle.get_style_context().add_class("wallpaper-muted")
            labels.pack_start(subtitle, False, False, 0)
            card.pack_start(labels, True, True, 0)
            row.add(card)
            listing.add(row)
        listing.show_all()
        listing.invalidate_filter()

    def set_selected(row):
        if row is None:
            return
        entry = row.entry
        current["entry"] = entry
        path = entry.get("local_file", "")
        try:
            if path and pathlib.Path(path).is_file():
                preview.set_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(path, 760, 420, True))
            else:
                preview.clear()
        except (OSError, ValueError, GLib.Error) as error:
            preview.clear()
            report_error(f"Cannot preview this image: {error}")
        detail_name.set_markup(f"<big><b>{GLib.markup_escape_text(entry['name'])}</b></big>")
        lines = [
            f"Theme: {entry['theme'] or 'Local / unassigned'}",
            f"Creator: {entry['creator'] or 'Unknown'}",
            f"License: {entry['license_name'] or 'Unknown'}",
            f"Redistribution: {entry['redistribution_status'].replace('-', ' ')}",
            f"File: {path or 'Not downloaded'}",
            f"Source: {entry['source_url'] or 'Not provided'}",
            f"License URL: {entry['license_url'] or 'Not provided'}",
        ]
        detail_info.set_text("\n".join(lines))
        actions["favorite"].set_label(
            "Unfavorite" if entry["id"] in state["favorites"] else "Favorite"
        )
        actions["source"].set_sensitive(bool(entry["source_url"]))
        actions["download"].set_sensitive(
            entry["redistribution_status"] in ("download-only", "redistributable")
            and bool(entry["source_url"])
        )
        actions["remove"].set_sensitive(entry["id"].startswith(("local-", "source-")))
        actions["apply"].set_sensitive(bool(path) and pathlib.Path(path).is_file())
        actions["assign"].set_sensitive(bool(path) and pathlib.Path(path).is_file())

    def add_button(action, callback):
        actions[action].connect("clicked", lambda *_: _safe_call(callback, report_error))

    def selected():
        entry = current["entry"]
        if not entry:
            raise WallpaperError("Select a wallpaper first.")
        return entry

    def apply_to(theme):
        entry = selected()
        state = assign_wallpaper(theme, entry, state)
        generator = CONFIG_HOME / "scripts/theme-generate"
        result = subprocess.run(
            [str(generator), theme], capture_output=True, text=True
        )
        if result.returncode:
            raise WallpaperError(result.stderr.strip() or result.stdout.strip())
        if theme == active:
            switcher = CONFIG_HOME / "scripts/switch-rice"
            result = subprocess.run(
                [str(switcher), theme], capture_output=True, text=True
            )
            if result.returncode:
                raise WallpaperError(result.stderr.strip() or result.stdout.strip())
        status_label.set_text(f"Assigned {entry['name']} to {theme}.")

    def randomize():
        state_now = _read_state()
        theme = active
        candidates = [
            entry for entry in list_wallpapers(state_now)
            if entry.get("local_file") and pathlib.Path(entry["local_file"]).is_file()
            and (not entry.get("theme") or entry["theme"] == theme)
        ]
        if not candidates:
            raise WallpaperError(f"No local wallpapers are available for {theme}.")
        choice = random.choice(candidates)
        state_now = assign_wallpaper(theme, choice, state_now)
        generator = CONFIG_HOME / "scripts/theme-generate"
        result = subprocess.run(
            [str(generator), theme], capture_output=True, text=True
        )
        if result.returncode:
            raise WallpaperError(result.stderr.strip() or result.stdout.strip())
        switcher = CONFIG_HOME / "scripts/switch-rice"
        result = subprocess.run(
            [str(switcher), theme], capture_output=True, text=True
        )
        if result.returncode:
            raise WallpaperError(result.stderr.strip() or result.stdout.strip())
        status_label.set_text(f"Randomized {theme}: {choice['name']}.")
        refresh()

    def open_source():
        url = selected()["source_url"]
        if not url:
            raise WallpaperError("No original source URL is available.")
        opener = shutil.which("xdg-open")
        if not opener:
            raise WallpaperError("xdg-open is not installed.")
        subprocess.Popen([opener, url])

    def download_selected():
        nonlocal state
        entry = selected()
        download_wallpaper(entry, state)
        state = _read_state()
        status_label.set_text(f"Downloaded and verified {entry['name']} from its original source.")
        refresh()

    def metadata_dialog(title, initial_name=""):
        dialog = Gtk.Dialog(title=title, transient_for=window, flags=0)
        dialog.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL,
                           "Save", Gtk.ResponseType.ACCEPT)
        grid = Gtk.Grid(column_spacing=8, row_spacing=8, margin=12)
        fields = {}
        specs = (
            ("name", "Wallpaper name"), ("creator", "Creator"),
            ("source_url", "Original source URL"), ("license_name", "License name"),
            ("license_url", "License URL"),
        )
        for row_index, (key, label) in enumerate(specs):
            grid.attach(Gtk.Label(label=label, xalign=0), 0, row_index, 1, 1)
            fields[key] = Gtk.Entry()
            grid.attach(fields[key], 1, row_index, 1, 1)
        fields["name"].set_text(initial_name)
        fields["license_name"].set_text("Unknown")
        grid.attach(Gtk.Label(label="Redistribution status", xalign=0), 0, len(specs), 1, 1)
        status_combo = Gtk.ComboBoxText()
        for status in ("unknown", "personal-only", "download-only", "redistributable"):
            status_combo.append_text(status)
        status_combo.set_active(0)
        grid.attach(status_combo, 1, len(specs), 1, 1)
        grid.attach(Gtk.Label(label="Theme (optional)", xalign=0), 0, len(specs) + 1, 1, 1)
        source_theme = Gtk.ComboBoxText()
        source_theme.append_text("")
        for theme in themes:
            source_theme.append_text(theme)
        source_theme.set_active(0)
        grid.attach(source_theme, 1, len(specs) + 1, 1, 1)
        dialog.get_content_area().add(grid)
        dialog.show_all()
        response = dialog.run()
        metadata = None
        if response == Gtk.ResponseType.ACCEPT:
            metadata = {key: field.get_text().strip() for key, field in fields.items()}
            metadata["redistribution_status"] = status_combo.get_active_text()
            metadata["theme"] = source_theme.get_active_text() or ""
        dialog.destroy()
        return metadata

    def import_local():
        nonlocal state
        dialog = Gtk.FileChooserDialog(
            title="Import wallpaper", parent=window,
            action=Gtk.FileChooserAction.OPEN,
        )
        dialog.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL,
                           Gtk.STOCK_OPEN, Gtk.ResponseType.ACCEPT)
        image_filter = Gtk.FileFilter()
        image_filter.set_name("Images")
        for extension in IMAGE_EXTENSIONS:
            image_filter.add_pattern("*" + extension)
        dialog.add_filter(image_filter)
        response = dialog.run()
        selected_path = dialog.get_filename() if response == Gtk.ResponseType.ACCEPT else None
        dialog.destroy()
        if selected_path:
            metadata = metadata_dialog("Import wallpaper details", pathlib.Path(selected_path).stem)
            if metadata is None:
                return
            entry = import_wallpaper(selected_path, metadata, state)
            state = _read_state()
            status_label.set_text(f"Added {entry['name']}. The original file was not moved or changed.")
            refresh()

    def source_dialog():
        nonlocal state
        metadata = metadata_dialog("Add wallpaper source")
        if metadata is not None:
            register_source(metadata, state)
            state = _read_state()
            status_label.set_text("Source saved. It will only download after you choose Download.")
            refresh()

    def remove_selected():
        nonlocal state
        entry = selected()
        if not entry["id"].startswith(("local-", "source-")):
            raise WallpaperError("Theme defaults cannot be removed.")
        remove_entry(entry["id"], state)
        state = _read_state()
        current["entry"] = None
        preview.clear()
        detail_name.set_text("Select a wallpaper")
        detail_info.set_text("")
        status_label.set_text("Entry removed. Any wallpaper file was left untouched.")
        refresh()

    add_button("apply", lambda: apply_to(active))

    def assign_selected():
        index = theme_combo.get_active()
        if index < 0:
            raise WallpaperError("Choose a theme first.")
        apply_to(themes[index])

    add_button("assign", assign_selected)
    add_button("random", randomize)
    add_button("source", open_source)
    add_button("download", download_selected)
    add_button("import", import_local)
    add_button("add_source", source_dialog)
    add_button("remove", remove_selected)
    actions["favorite"].connect("clicked", lambda *_: _toggle_favorite())

    def toggle_favorite():
        nonlocal state
        entry = selected()
        state = set_favorite(entry["id"], entry["id"] not in state["favorites"], state)
        listing.invalidate_filter()
        set_selected(listing.get_selected_row())

    def _toggle_favorite():
        _safe_call(toggle_favorite, report_error)

    def filter_changed(*_):
        listing.invalidate_filter()

    search.connect("search-changed", filter_changed)
    filter_box.connect("changed", filter_changed)
    theme_filter.connect("changed", filter_changed)
    listing.connect("row-selected", lambda _, row: set_selected(row))
    refresh()
    if listing.get_row_at_index(0):
        listing.select_row(listing.get_row_at_index(0))

    def close_on_escape(_, event):
        if event.keyval == Gdk.KEY_Escape:
            window.destroy()
            return True
        return False

    window.connect("key-press-event", close_on_escape)
    window.connect("destroy", Gtk.main_quit)
    window.show_all()
    window.present()
    Gtk.main()


def _row_visible(row, search, filter_box, theme_filter, state):
    entry = getattr(row, "entry", {})
    query = search.get_text().strip().casefold()
    haystack = " ".join(str(entry.get(key, "")) for key in (
        "name", "creator", "theme", "license_name", "redistribution_status"
    )).casefold()
    selected_filter = filter_box.get_active_text()
    status_match = selected_filter in (None, "All licenses", "Favorites") or (
        entry.get("redistribution_status", "").replace("-", " ").title() == selected_filter
    )
    selected_theme = theme_filter.get_active_text()
    theme_match = selected_theme in (None, "All themes") or entry.get("theme") == selected_theme
    favorite_match = selected_filter != "Favorites" or entry.get("id") in state["favorites"]
    return query in haystack and status_match and theme_match and favorite_match


def _safe_call(callback, report_error):
    try:
        callback()
    except (WallpaperError, OSError, urllib.error.URLError, ValueError) as error:
        report_error(error)


if __name__ == "__main__":
    import sys
    try:
        open_hub()
    except (WallpaperError, ImportError) as error:
        print(f"wallpaper-hub: {error}", file=sys.stderr)
        raise SystemExit(1) from error
