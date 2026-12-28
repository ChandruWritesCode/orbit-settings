# SPDX-License-Identifier: GPL-3.0-only
"""Icon layouts for Orbit's Material workspace overview."""
import os
import re
import subprocess
import tempfile
from pathlib import Path
from orbit_platform import qt_tool

STYLES = (
    ("Material rows", "One row per workspace. Icons rise in sequence."),
    ("Magnifying dock", "Point at an icon to lift it and gently enlarge its neighbours."),
    ("Workspace groups", "Compact grids with an animated workspace indicator."),
    ("Radial switcher", "Icons fan out around each workspace number."),
    ("Radial dock", "A ring with dock magnification. Point at a window to lift it outwards."),
)
MARK = "readonly property int orbitMotion: "
# Recognise the unmodified first five-style release, regardless of selected style.
LEGACY = "a31883bb94fb6bf3b8181d3ca21cee5b85d01d5a25cd8c6ef4b5eac0e251e573"
TEMPLATE = Path(__file__).with_name("overview.qml")


def current(source):
    hit = re.search(re.escape(MARK) + r'([1-5])\b', source)
    return int(hit[1]) if hit else 0


def render(source, style):
    if style not in range(1, 6):
        raise ValueError("Choose one of the five motion styles.")
    import hashlib
    if current(source):
        normalized = source.replace(MARK + str(current(source)), MARK + "5", 1)
        if hashlib.sha256(normalized.encode()).hexdigest() != LEGACY:
            # Retain locally tuned animations and third-party changes.
            return source.replace(MARK + str(current(source)), MARK + str(style), 1)
    else:
        import orbit
        if source != orbit.MATERIAL_QML:
            raise ValueError("Custom overview detected. Existing files were preserved.")
    return TEMPLATE.read_text().replace(MARK + "5", MARK + str(style), 1)


def write(path, text):
    if path.is_symlink():
        raise ValueError("Refusing a symbolic link at " + str(path))
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as out:
        out.write(text)
        out.flush()
        os.fsync(out.fileno())
    os.replace(out.name, path)


def apply(path, state, style, default, expected):
    import hashlib
    import json
    def digest(s):
        return hashlib.sha256(s.encode()).hexdigest()
    snapshot = state / "workspace-motion.json"
    old = path.read_text() if path.exists() else None
    if old != expected or path.is_symlink() or snapshot.is_symlink():
        raise ValueError("Overview changed or linked. Reopen Orbit and review your files.")
    meta = json.loads(snapshot.read_text()) if snapshot.exists() else None
    if style == 0:
        if not meta or old is None or digest(old) != meta["installed"]:
            raise ValueError("No matching backup. Preserved the current overview.")
        new = meta["original"]
    else:
        new = render(default if old is None else old, style)
    if new == old:
        return
    if new is not None:
        with tempfile.TemporaryDirectory() as d:
            file = Path(d) / "shell.qml"
            file.write_text(new)
            subprocess.run([qt_tool("qmlcachegen"),"-o",str(file)+"c",str(file)],check=True)
    if (path.read_text() if path.exists() else None) != old:
        raise ValueError("Overview was edited during validation.")
    if style:
        original = meta["original"] if meta and old is not None and digest(old)==meta["installed"] else old
        write(snapshot,json.dumps(dict(original=original, installed=digest(new))))
    try:
        if new is None:
            path.unlink()
        else:
            write(path,new)
    except BaseException:
        if style:
            if meta:
                write(snapshot,json.dumps(meta))
            else:
                snapshot.unlink(missing_ok=True)
        raise
    if not style:
        snapshot.unlink()


def show(studio):
    from PyQt6.QtWidgets import QDialog, QVBoxLayout, QLabel, QRadioButton, QButtonGroup, QPushButton
    w, api = studio.w, studio.o
    if w.dirty():
        raise ValueError("Apply or discard pending edits first.")
    path = api.CFG / "quickshell/orbit-overview/shell.qml"
    old = path.read_text() if path.is_file() else None
    dialog = QDialog(w)
    dialog.setWindowTitle("Workspace motion")
    dialog.setMinimumWidth(480)
    layout = QVBoxLayout(dialog)
    layout.addWidget(QLabel("One icon per window. Hover for its title."))
    choices = QButtonGroup(dialog)
    for number, (title, description) in enumerate(STYLES, 1):
        radio = QRadioButton(title)
        choices.addButton(radio, number)
        radio.setChecked(number == (current(old or "") or 5))
        layout.addWidget(radio)
        label = QLabel(description)
        label.setWordWrap(True)
        label.setContentsMargins(24,0,0,10)
        layout.addWidget(label)
    def save(number):
        if w.dirty():
            raise ValueError("Apply or discard pending edits first.")
        apply(path,api.STATE,number,api.MATERIAL_QML,old)
        dialog.accept()
        w.reload(True)
    if (api.STATE/"workspace-motion.json").exists():
        restore = QPushButton("Restore previous overview")
        restore.clicked.connect(studio.guard(lambda:save(0)))
        layout.addWidget(restore)
    button = QPushButton("Apply for next overview")
    button.clicked.connect(studio.guard(lambda:save(choices.checkedId())))
    layout.addWidget(button)
    if not w.shell_only:
        remove="-- Orbit overview backdrop" in w.raw.get("u","")
        action=QPushButton(("Remove" if remove else "Add")+" Super+Up / Down and blur")
        action.clicked.connect(studio.guard(lambda:(controls(studio,remove),dialog.accept())))
        layout.addWidget(action)
    dialog.exec()

def controls(studio, undo=False):
    """Change only Orbit's two shortcut entries and its layer rule."""
    api, w = studio.o, studio.w
    if w.dirty() or w.shell_only:
        raise ValueError("Save pending changes first. Requires the Caelestia Lua configuration.")
    rows = [dict(kind="action",target="Overview",key="SUPER + Up",name="Open workspace overview",trigger="press",enabled=True),
            dict(kind="command",target="/usr/bin/qs ipc -c orbit-overview call overview close",key="SUPER + Down",name="Close workspace overview",trigger="press",enabled=True)]
    rule = '-- Orbit overview backdrop\nhl.layer_rule({ match = { namespace = "^orbit-overview$" }, blur = true, xray = false, ignore_alpha = 0.01 })\n'
    before=api.read_settings()
    src=before["u"]
    base, existing=api.extract_shortcuts(src)
    if undo:
        if not all(row in existing for row in rows) or src.count(rule)!=1:
            raise ValueError("No matching shortcut pair and layer rule. Kept your bindings.")
        existing=[row for row in existing if row not in rows]
        base=base.replace(rule,"",1)
    else:
        if not (api.CFG / "quickshell/orbit-overview/shell.qml").is_file():
            raise ValueError("Apply an overview style first.")
        live=api.live_keys()
        if live is None: raise ValueError("Open Orbit from Hyprland to check existing bindings.")
        used={api.shortcut_id(row["key"]) for row in existing}
        for row in rows:
            key=api.shortcut_id(row["key"])
            if key in used or live.get(key): raise ValueError("Already bound. Kept "+key)
        if rule in base: raise ValueError("Overview layer rule already installed.")
        if not existing:
            base+=("" if base.endswith("\n") else "\n")+api.KEY_MARK+"\n"
        existing+=rows
        base=rule+base
    updated=base.replace(api.KEY_MARK+"\n",api.shortcut_lua(existing),1)
    if api.extract_shortcuts(updated)[1]!=existing: raise ValueError("Shortcut check failed.")
    if w.ask(("Remove" if undo else "Apply")+" Super+Up, Super+Down and the overview blur rule?"):
        api.commit(before,dict(before,u=updated))
        w.reload(True)
