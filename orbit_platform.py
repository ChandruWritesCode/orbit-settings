# SPDX-License-Identifier: GPL-3.0-only
"""Runtime probes shared by the installer, editor and optional QML patches."""
import os
import platform
import shutil
import sysconfig
from pathlib import Path


def distro():
    try:
        return platform.freedesktop_os_release()
    except (OSError, AttributeError):
        return {}


def dependency_hint():
    info = distro()
    families = {info.get("ID"), *info.get("ID_LIKE", "").split()}
    if "arch" in families:
        return "sudo pacman -S --needed python python-pyqt6 python-gobject qt6-declarative"
    if families & {"fedora", "rhel"}:
        return "sudo dnf install python3 python3-pyqt6 python3-gobject"
    if families & {"debian", "ubuntu"}:
        return "sudo apt install python3 python3-pyqt6 python3-gi"
    return "Install PyQt6 for the Python interpreter running Orbit."


def qt_dirs():
    try:
        from PyQt6.QtCore import QLibraryInfo as qt
    except ImportError:
        pass
    else:
        for kind in (qt.LibraryPath.LibraryExecutablesPath, qt.LibraryPath.BinariesPath):
            yield Path(qt.path(kind))
    arch = sysconfig.get_config_var("MULTIARCH")
    roots = [Path("/usr/lib/qt6"), Path("/usr/lib64/qt6"), Path("/usr/local/lib/qt6")]
    if arch:
        roots.append(Path("/usr/lib") / arch / "qt6")
    for root in roots:
        yield root / "libexec"
        yield root / "bin"


def qt_tool(name):
    key = "ORBIT_" + name.upper()
    override = os.environ.get(key)
    if override:
        path = shutil.which(override)
        if path:
            return path
        raise RuntimeError(f"Invalid {key} executable: {override}")
    for folder in qt_dirs():
        path = shutil.which(str(folder / name))
        if path:
            return path
    for binary in (name + "6", name + "-qt6", name):
        path = shutil.which(binary)
        if path:
            return path
    raise RuntimeError(f"Missing Qt 6 {name}. Install Qt 6 declarative tools or set {key} to its path.")
