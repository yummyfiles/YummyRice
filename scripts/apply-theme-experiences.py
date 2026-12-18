#!/usr/bin/env python3
import argparse
import json
import os
import pathlib
import re
import shlex
import shutil
import stat
import subprocess
import tempfile
from datetime import datetime


HOME = pathlib.Path.home()
CONFIG_HOME = pathlib.Path(os.environ.get("XDG_CONFIG_HOME", HOME / ".config"))
DEFAULT_RICE_ROOT = CONFIG_HOME / "rices"
DEFAULT_EXPERIENCE_FILE = CONFIG_HOME / "yummyfiles/theme-experiences.json"
ALLOWED_EFFECTS = {"fade", "popin", "slide"}


def script_binding(key, command):
    executable = shlex.quote(str(CONFIG_HOME / "scripts" / command))
    return f'hl.bind(mainMod .. "{key}", hl.dsp.exec_cmd({json.dumps(executable)}))'


def replace_script_binding(text, theme, key, command, allow_missing=False):
    pattern = re.compile(
        rf'(?m)^(?P<indent>[ \t]*)hl\.bind\(mainMod \.\. "{re.escape(key)}",.*$'
    )
    matches = list(pattern.finditer(text))
    if not matches and allow_missing:
        anchor = re.search(r'(?m)^(?P<indent>[ \t]*)hl\.bind\(mainMod \.\. " \+ T",.*$', text)
        if not anchor:
            raise ValueError(f"{theme}: Super+T theme selector binding not found")
        line = anchor.group("indent") + script_binding(key, command)
        return text[:anchor.end()] + "\n" + line + text[anchor.end():]
    if len(matches) != 1:
        raise ValueError(f"{theme}: expected one {key} script binding")
    match = matches[0]
    if command not in match.group(0):
        raise ValueError(f"{theme}: {key} is already bound to another command")
    replacement = match.group("indent") + script_binding(key, command)
    return text[:match.start()] + replacement + text[match.end():]


def replace_browser_binding(text, theme):
    pattern = re.compile(r'(?m)^(?P<indent>[ \t]*)hl\.bind\(mainMod \.\. " \+ B",.*$')
    matches = list(pattern.finditer(text))
    if len(matches) != 1:
        raise ValueError(f"{theme}: expected one Super+B browser binding")
    match = matches[0]
    replacement = match.group("indent") + 'hl.bind(mainMod .. " + B", hl.dsp.exec_cmd("xdg-open about:blank"))'
    return text[:match.start()] + replacement + text[match.end():]


def format_number(value):
    return f"{value:g}"


def render_animation_block(settings, indent):
    curve = settings["curve"]
    fade_curve = settings["fade_curve"]
    curve_defs = [
        f'"{curve["name"]}, {", ".join(format_number(v) for v in curve["coords"])}"',
        f'"{fade_curve["name"]}, {", ".join(format_number(v) for v in fade_curve["coords"])}"',
    ]
    animations = [
        f'"windows, 1, {settings["window_duration"]}, {curve["name"]}, {settings["window_effect"]}"',
        f'"windowsOut, 1, {settings["out_duration"]}, {fade_curve["name"]}, {settings["window_effect"]}"',
        f'"fade, 1, {settings["fade_duration"]}, {fade_curve["name"]}"',
        f'"workspaces, 1, {settings["workspace_duration"]}, {curve["name"]}, {settings["workspace_effect"]}"',
        '"border, 1, 4, default"',
    ]
    inner = indent + "    "
    deeper = inner + "    "
    lines = [
        "animations = {",
        inner + "enabled = true,",
        inner + "bezier = {",
        *(deeper + item + "," for item in curve_defs),
        inner + "},",
        inner + "animation = {",
        *(deeper + item + "," for item in animations),
        inner + "},",
        indent + "},",
    ]
    return "\n".join(lines)


def validate_settings(theme, settings):
    for curve_key in ("curve", "fade_curve"):
        curve = settings.get(curve_key, {})
        name = curve.get("name", "")
        coords = curve.get("coords", [])
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", name):
            raise ValueError(f"{theme}: invalid {curve_key} name")
        if len(coords) != 4 or any(not isinstance(value, (int, float)) or not 0 <= value <= 1 for value in coords):
            raise ValueError(f"{theme}: {curve_key} must have four coordinates between 0 and 1")
    for key in ("window_duration", "out_duration", "fade_duration", "workspace_duration"):
        value = settings.get(key)
        if not isinstance(value, int) or not 1 <= value <= 10:
            raise ValueError(f"{theme}: {key} must be an integer from 1 to 10")
    for key in ("window_effect", "workspace_effect"):
        if settings.get(key) not in ALLOWED_EFFECTS:
            raise ValueError(f"{theme}: unsupported {key}")


def replace_animation_block(text, theme, settings):
    match = re.search(r"(?m)^(?P<indent>[ \t]*)animations\s*=\s*\{", text)
    if not match:
        raise ValueError(f"{theme}: animations table not found")
    if re.search(r"(?m)^[ \t]*animations\s*=", text[match.end():]):
        raise ValueError(f"{theme}: multiple animations tables found")

    start = match.start()
    open_brace = text.find("{", match.start(), match.end())
    depth = 0
    quote = None
    escaped = False
    end = None
    for index in range(open_brace, len(text)):
        char = text[index]
        if quote:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            continue
        if char in ("'", '"'):
            quote = char
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                end = index + 1
                break
    if end is None:
        raise ValueError(f"{theme}: unterminated animations table")

    while end < len(text) and text[end] in " \t":
        end += 1
    if end < len(text) and text[end] == ",":
        end += 1
    indent = match.group("indent")
    rendered = render_animation_block(settings, indent)
    updated = text[:start] + indent + rendered + text[end:]

    for key, command in (
        (" + T", "theme-select"),
        (" + SHIFT + R", "rofi-rices"),
    ):
        updated = replace_script_binding(updated, theme, key, command)
    updated = replace_script_binding(updated, theme, " + N", "notification-center", allow_missing=True)
    updated = replace_script_binding(updated, theme, " + W", "wallpaper-hub", allow_missing=True)
    updated = replace_browser_binding(updated, theme)
    return updated


def prepare_file(path, content):
    mode = stat.S_IMODE(path.stat().st_mode)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        handle.write(content)
        temp_path = pathlib.Path(handle.name)
    os.chmod(temp_path, mode)
    return temp_path


def main():
    parser = argparse.ArgumentParser(description="Apply theme-specific motion and desktop utility shortcuts.")
    parser.add_argument("--rice-root", type=pathlib.Path, default=DEFAULT_RICE_ROOT)
    parser.add_argument("--experience-file", type=pathlib.Path, default=DEFAULT_EXPERIENCE_FILE)
    parser.add_argument("--backup-dir", type=pathlib.Path)
    args = parser.parse_args()

    if not args.rice_root.is_dir():
        parser.error(f"rice directory does not exist: {args.rice_root}")
    try:
        data = json.loads(args.experience_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        parser.error(f"cannot read theme experience metadata: {error}")
    themes = data.get("themes")
    if not isinstance(themes, dict):
        parser.error("theme experience metadata must contain a themes object")

    profiles = []
    for directory in sorted(args.rice_root.iterdir()):
        config = directory / "hypr/hyprland.lua"
        if not directory.is_dir() or not config.is_file():
            continue
        settings = themes.get(directory.name, {}).get("hyprland")
        if not isinstance(settings, dict):
            parser.error(f"missing Hyprland experience for {directory.name}")
        try:
            validate_settings(directory.name, settings)
            original = config.read_text(encoding="utf-8")
            updated = replace_animation_block(original, directory.name, settings)
        except (OSError, UnicodeError, ValueError, KeyError) as error:
            parser.error(str(error))
        if updated != original:
            profiles.append((directory.name, config, original, updated))

    if not profiles:
        print("Theme experiences are already up to date.")
        return

    backup_root = args.backup_dir
    if backup_root is None:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup_root = HOME / ".config/yummyfiles/backups" / f"theme-experiences-{stamp}" / "rices"
    backup_root.mkdir(parents=True, exist_ok=True)

    staged = []
    backed_up = []
    try:
        for theme, path, original, updated in profiles:
            relative = path.relative_to(args.rice_root)
            backup = backup_root / relative
            backup.parent.mkdir(parents=True, exist_ok=True)
            if backup.exists():
                raise FileExistsError(f"refusing to overwrite backup: {backup}")
            shutil.copy2(path, backup)
            backed_up.append(backup)
            temp_path = prepare_file(path, updated)
            staged.append((theme, path, temp_path))
            if shutil.which("luac"):
                result = subprocess.run(["luac", "-p", str(temp_path)], capture_output=True, text=True)
                if result.returncode:
                    raise ValueError(f"{theme}: generated Lua failed syntax validation: {result.stderr.strip()}")

        replaced = []
        try:
            for theme, path, temp_path in staged:
                os.replace(temp_path, path)
                replaced.append((path, backup_root / path.relative_to(args.rice_root)))
        except OSError:
            for path, backup in reversed(replaced):
                shutil.copy2(backup, path)
            raise
    except (OSError, ValueError) as error:
        for _, _, temp_path in staged:
            temp_path.unlink(missing_ok=True)
        for backup in backed_up:
            backup.unlink(missing_ok=True)
        raise SystemExit(f"could not apply theme experiences: {error}") from error

    print(f"Updated {len(profiles)} Hyprland profiles; backups: {backup_root}")


if __name__ == "__main__":
    main()
