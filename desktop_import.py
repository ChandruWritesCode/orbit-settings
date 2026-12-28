# SPDX-License-Identifier: GPL-3.0-only
"""Preview, apply and restore the optional desktop from a user account."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parent
SHELL = ".config/quickshell/caelestia"
TREES = (SHELL, ".config/quickshell/desktop-widget-control", ".config/quickshell/orbit-overview")
STATE = ".local/state/orbit-desktop"
SHELL_JSON = ".config/caelestia/shell.json"


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def files():
    for name, digest in json.loads((ROOT / "desktop.json").read_text()).items():
        rel = Path(name)
        require(not rel.is_absolute() and ".." not in rel.parts and rel.parts[0] in ("config", "local"),
                "Unexpected desktop path")
        source = ROOT / "desktop" / rel
        require(not source.is_symlink() and hashlib.sha256(source.read_bytes()).hexdigest() == digest,
                "Desktop file changed or damaged: " + name)
        yield "." + name, source


def shell_base(home):
    for base in (Path("/etc/xdg/quickshell/caelestia"), Path("/usr/share/quickshell/caelestia"),
                 home / SHELL, home / ".local/share/quickshell/caelestia"):
        if all((base / f).is_file() for f in ("shell.qml", "modules/lock/Pam.qml",
                                              "services/Brightness.qml", "assets/pam.d/passwd")):
            return base.resolve()
    raise RuntimeError("Install the Caelestia 2.5 shell with its QML files and assets first.")


def merge(target, values):
    for key, value in values.items():
        if isinstance(value, dict) and isinstance(target.get(key), dict):
            merge(target[key], value)
        else:
            target[key] = value


def exists(p):
    return p.is_symlink() or p.exists()


def safe(home, key):
    p = home / key
    require(home in p.parents and ".." not in p.parts, "Invalid target")
    for parent in p.parents:
        if parent == home:
            break
        require(not parent.is_symlink(), f"Linked parent {parent}. Use a normal directory first.")
    return p


def stage(home, stage_dir, tracking):
    for var, default in (("XDG_CONFIG_HOME", ".config"), ("XDG_STATE_HOME", ".local/state"),
                         ("DWC_CONFIG_DIR", ".config/desktop-widget-control")):
        require(not os.environ.get(var) or Path(os.environ[var]) == home / default,
                f"Desktop import requires the standard {var} directory.")
    base = shell_base(home)
    for exe in ("Hyprland", "qs", "caelestia"):
        require(shutil.which(exe), "Missing required program " + exe)
    require((home / SHELL_JSON).is_file(), "Save a Caelestia setting first.")
    # Start from the installed distribution's assets, PAM and unchanged QML.
    local = home / SHELL
    for directory in ("assets", "components", "modules", "services", "utils"):
        src = base / directory
        require(not any(p.is_symlink() for p in src.rglob("*")), f"Linked files in {src}")
        shutil.copytree(src, stage_dir / SHELL / directory, ignore=shutil.ignore_patterns(
            "__pycache__", "*.bak", "*.backup*", ".git", "*.before-*"))
    if local.is_dir() and local.resolve() != base:
        for rel in ("modules/lock/Pam.qml", "modules/lock/center/StateMessage.qml"):
            if (local / rel).is_file():
                shutil.copyfile(local / rel, stage_dir / SHELL / rel)
        pam = local / "assets/pam.d"
        if pam.is_dir():
            for file in pam.iterdir():
                if file.is_file():
                    shutil.copyfile(file, stage_dir / SHELL / "assets/pam.d" / file.name)
    if (base / "LICENSE").is_file():
        shutil.copyfile(base / "LICENSE", stage_dir / SHELL / "LICENSE")
    keys = []
    for key, source in files():
        dest = stage_dir / key
        dest.parent.mkdir(parents=True, exist_ok=True)
        original = home / key
        if key in (".config/hypr/hyprland/execs.lua", ".config/hypr/hyprland/env.lua",
                   ".config/hypr/hyprland/input.lua", ".config/caelestia/orbit-live.json") and original.is_file():
            shutil.copyfile(original, dest)
            continue
        if key == SHELL_JSON:
            data = json.loads(original.read_text())
            merge(data, json.loads(source.read_text()))
            dest.write_text(json.dumps(data, indent=4, ensure_ascii=False) + "\n")
        else:
            shutil.copyfile(source, dest)
        if key.startswith(".local/bin/") or key.endswith(".sh"):
            dest.chmod(0o700)
        if not key.startswith(".config/quickshell/"):
            keys.append(key)
    # Preserve local monitor blocks, never force the source laptop's mode or HDR.
    gui = ".config/hypr/hyprland-gui.lua"
    if (home / gui).is_file():
        old = (home / gui).read_text()
        if "-- Monitors\n" in old:
            with (stage_dir / gui).open("a") as f:
                f.write("\n-- Monitors\n" + old.split("-- Monitors\n", 1)[1])
    variables = stage_dir / ".config/caelestia/hypr-vars.lua"
    text = variables.read_text()
    for name, preferred, options in (
        ("terminal", "ptyxis --new-window", ["foot", "kitty", "alacritty", "wezterm"]),
        ("fileExplorer", "nautilus --new-window", ["thunar", "dolphin", "nemo"]),
        ("browser", "flatpak run app.zen_browser.zen", ["zen-browser", "firefox", "chromium"])):
        if name == "browser" or not shutil.which(preferred.split()[0]):
            alt = next((x for x in options if shutil.which(x.split()[0])), None)
            if alt:
                text = text.replace('"' + preferred + '"', '"' + alt + '"')
    variables.write_text(text)
    for kind, old, rel in (("Mains", "ADP0", ".config/caelestia/hypr-user.lua"),
                           ("Battery", "BAT0", ".config/quickshell/desktop-widget-control/ui/DwcData.qml")):
        for supply in sorted(Path("/sys/class/power_supply").glob("*/type")):
            if supply.read_text().strip() == kind and supply.parent.name.replace("_", "").isalnum():
                path = stage_dir / rel
                path.write_text(path.read_text().replace("/power_supply/"+old+"/", "/power_supply/"+supply.parent.name+"/"))
                break
    meter = stage_dir / SHELL / "services/OrbitScreenTime.qml"
    if tracking:
        meter.write_text(meter.read_text().replace("property bool recording: false", "property bool recording: true"))
    # Route Super+Return to an installed terminal when Foot is absent.
    if not shutil.which("foot"):
        user = stage_dir / ".config/caelestia/hypr-user.lua"
        user.write_text(user.read_text().replace('hl.dsp.exec_cmd("foot")', 'hl.dsp.exec_cmd(require("variables").terminal)'))
    # Verify the staged Lua in an isolated home before moving anything into place.
    run = stage_dir / "run"
    run.mkdir(mode=0o700)
    env = dict(os.environ, HOME=str(stage_dir), XDG_CONFIG_HOME=str(stage_dir / ".config"),
               XDG_RUNTIME_DIR=str(run), XDG_STATE_HOME=str(stage_dir / ".local/state"))
    result = subprocess.run(["Hyprland", "--verify-config", "-c", str(stage_dir / ".config/hypr/hyprland.lua")],
                            env=env, text=True, capture_output=True, timeout=20)
    log = result.stdout + result.stderr
    require(result.returncode == 0 and "config ok" in log.lower(), "Hyprland rejected the desktop.\n" + log[-1000:])
    return keys + list(TREES)


def snapshot(home, keys):
    result = {}
    for key in keys:
        p = safe(home, key)
        if exists(p):
            stat = p.lstat()
            result[key] = [stat.st_dev, stat.st_ino, stat.st_mtime_ns, stat.st_size]
        else:
            result[key] = None
    return result


def restore(home, folder):
    # Moving current files aside also preserves edits made after the import.
    changes = json.loads((folder / "plan.json").read_text())
    for key, before in reversed(list(changes.items())):
        target = safe(home, key)
        old, saved = folder / "before" / key, folder / "after" / key
        if before is not None and not exists(old):
            continue
        if before is None and exists(folder / "stage" / key):
            continue
        if exists(target):
            require(not exists(saved), "Conflict during restore: " + key)
            saved.parent.mkdir(parents=True, exist_ok=True)
            target.rename(saved)
        if before is not None:
            old.rename(target)
    (folder / "plan.json").rename(folder / "restored.json")


def operate(action, tracking=False, expected=None):
    require(os.getuid() != 0, "Run Orbit without sudo.")
    home = Path.home()
    state = safe(home, STATE + "/lock").parent
    require(not (state / "lock").is_symlink(), "Linked desktop import lock")
    state.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (state / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        last = next(iter(sorted(state.glob("*/plan.json"), reverse=True)), None)
        if action == "restore":
            require(last, "No desktop import to restore.")
            restore(home, last.parent)
            return "Desktop restored. Later versions are saved in " + str(last.parent / "after")
        require(not last or (last.parent / "complete").exists(), "Restore the interrupted import first.")
        folder = Path(tempfile.mkdtemp(prefix=str(time.time_ns())+"-", dir=state))
        try:
            work = folder / "stage"
            keys = stage(home, work, tracking)
            changes = snapshot(home, keys)
            for key in keys:
                target = home / key
                require(key in TREES or not target.is_dir(), f"Expected a file at {target}")
            for key in keys:
                p = home / key
                ancestor = next(parent for parent in p.parents if parent.exists())
                require(ancestor.stat().st_dev == state.stat().st_dev, "Backup requires the same filesystem: "+key)
            if action == "preview":
                return changes
            require(action == "apply" and changes == expected, "Files changed. Preview again.")
            (folder / "plan.json").write_text(json.dumps(changes))
            try:
                for key, before in changes.items():
                    target = safe(home, key)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    if before is not None:
                        backup = folder / "before" / key
                        backup.parent.mkdir(parents=True, exist_ok=True)
                        target.rename(backup)
                    (work / key).rename(target)
                safe(home, ".local/state/orbit-window-memory/windows.json").parent.mkdir(parents=True, exist_ok=True)
                if tracking:
                    usage = safe(home, ".local/state/orbit-screen-time/usage.json")
                    usage.parent.mkdir(parents=True, exist_ok=True)
                    if not exists(usage):
                        with usage.open("x") as f:
                            f.write("{}")
                (folder / "complete").touch()
            except BaseException:
                restore(home, folder)
                raise
            return "Desktop imported. Backup in " + str(folder)
        finally:
            if not (folder / "plan.json").exists() and not (folder / "restored.json").exists():
                shutil.rmtree(folder)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--restore", action="store_true", help="Restore the latest desktop backup")
    args = parser.parse_args()
    print(operate("restore" if args.restore else "preview"))


def show(studio):
    from PyQt6.QtWidgets import QCheckBox, QMessageBox, QPlainTextEdit
    from studio import dlg, note, line

    window = studio.w
    require(not window.dirty(), "Apply or discard your pending edits first.")
    dialog, layout = dlg(window, "Chandru’s desktop", 760, 620)
    note(layout, "Import scrolling, gestures, shortcuts, animations, the overview, dashboard, phone tools, widgets and Orbit Pad. This replaces the three listed Quickshell folders and changes executable scripts and Hyprland startup files. Review the source before importing.")
    note(layout, "Use Caelestia 2.5 with Lua Hyprland. Your own accounts, phone pairing, wallpaper, weather and timetable need local setup. Widget positions assume a 1920 × 1200 display. Save your work before continuing.")
    tracking = QCheckBox("Record app usage locally for Screen Time")
    layout.addWidget(tracking)
    report = QPlainTextEdit()
    report.setReadOnly(True)
    layout.addWidget(report, 1)
    row = line(layout)
    plan = None

    def reset():
        nonlocal plan
        plan = None
        apply_button.setEnabled(False)
        report.setPlainText("Choose Preview to validate Hyprland and list the paths that will change.")

    def preview():
        nonlocal plan
        reset()
        plan = operate("preview", tracking.isChecked())
        missing = [x for x in ("foot","gtk-launch","wl-paste","cliphist","scrcpy","adb","ffmpeg","asusctl","nmcli") if not shutil.which(x)]
        lines = ["Hyprland accepted the staged Lua configuration.",
                 "Optional programs missing: " + (", ".join(missing) or "none detected"), ""]
        lines.extend(("Replace   " if before else "Create    ") + "~/" + key for key, before in plan.items())
        report.setPlainText("\n".join(lines))
        apply_button.setEnabled(True)

    def finish(action):
        require(not window.dirty(), "Close this dialog and review pending edits first.")
        question = ("Back up your current desktop and import these files? Hyprland may reload immediately."
                    if action == "apply" else "Restore the last desktop backup? Current versions of the affected files will be moved aside.")
        if QMessageBox.question(dialog, "Confirm desktop changes", question,
                                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return
        result = operate(action, tracking.isChecked(), plan)
        QMessageBox.information(dialog, "Desktop updated", result + "\nOrbit will close. Log out and back in to load the desktop.")
        dialog.accept()
        window.close()

    studio.button(row, "Preview", preview)
    apply_button = studio.button(row, "Import desktop", lambda: finish("apply"), True)
    studio.button(row, "Restore previous desktop", lambda: finish("restore"))
    tracking.toggled.connect(reset)
    reset()
    dialog.exec()
