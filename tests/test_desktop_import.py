# SPDX-License-Identifier: GPL-3.0-only
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import desktop_import as desktop


class DesktopImport(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.shell = self.home / desktop.SHELL_JSON
        self.shell.parent.mkdir(parents=True)
        self.shell.write_text('{"lock":{"enableHowdy":false},"services":{"weatherLocation":"Home"}}')
        self.base = self.home / 'package'
        for directory in ('modules/lock', 'services', 'assets/pam.d', 'components', 'utils'):
            (self.base / directory).mkdir(parents=True)
        (self.base / 'modules/lock/Pam.qml').write_text("package authentication")
        for mock in [patch.dict(os.environ, HOME=temp.name, XDG_CONFIG_HOME=str(self.home/'.config'),
                                XDG_STATE_HOME=str(self.home/'.local/state'), DWC_CONFIG_DIR=""),
                     patch.object(desktop, "shell_base", return_value=self.base),
                     patch.object(os, 'getuid', return_value=1000),
                     patch.object(desktop.shutil, "which", side_effect=lambda x: "/usr/bin/"+x),
                     patch.object(desktop.subprocess, "run")]:
            self.process = mock.start()
            self.addCleanup(mock.stop)
        self.process.return_value.returncode = 0
        self.process.return_value.stdout = "config ok"
        self.process.return_value.stderr = ""

    def test_preview_import_and_restore(self):
        original = self.shell.read_bytes()
        linked = self.home / desktop.SHELL
        linked.parent.mkdir(parents=True)
        linked.symlink_to(self.base)
        plan = desktop.operate("preview")
        self.assertEqual(self.shell.read_bytes(), original)
        self.assertTrue(linked.is_symlink())
        desktop.operate("apply", False, plan)
        self.assertFalse(linked.is_symlink())
        self.assertEqual((linked / "modules/lock/Pam.qml").read_text(), "package authentication")
        data = json.loads(self.shell.read_text())
        self.assertFalse(data["lock"]["enableHowdy"])
        self.assertEqual(data["services"]["weatherLocation"], "Home")
        self.assertIn("recording: false", (linked / 'services/OrbitScreenTime.qml').read_text())
        self.assertTrue((self.home / ".local/bin/dwc").stat().st_mode & 0o100)
        self.assertFalse((self.home / ".local/state/orbit-screen-time/usage.json").exists())
        desktop.operate("restore")
        self.assertEqual(self.shell.read_bytes(), original)
        self.assertTrue(linked.is_symlink())
        self.assertFalse((self.home / ".config/hypr/hyprland.lua").exists())

    def test_declines_stale_plan_and_invalid_lua(self):
        plan = desktop.operate("preview")
        self.shell.write_text("{}")
        with self.assertRaisesRegex(RuntimeError, "Files changed"):
            desktop.operate("apply", False, plan)
        self.process.return_value.returncode = 1
        with self.assertRaisesRegex(RuntimeError, "Hyprland rejected"):
            desktop.operate("preview")
        self.assertEqual(self.shell.read_text(), "{}")

    def test_interrupted_apply(self):
        plan = desktop.operate("preview")
        original = self.shell.read_bytes()
        rename = Path.rename
        def interrupt(path, target):
            if target == self.shell and "stage" in path.parts:
                raise OSError("simulated disk error")
            return rename(path, target)
        with patch.object(Path, "rename", interrupt), self.assertRaisesRegex(OSError, "disk"):
            desktop.operate("apply", False, plan)
        self.assertEqual(self.shell.read_bytes(), original)
        self.assertFalse((self.home / ".config/caelestia/hypr-user.lua").exists())

    def test_bundle(self):
        entries = dict(desktop.files())
        self.assertIn(".config/caelestia/hypr-user.lua", entries)
        self.assertIn(".config/quickshell/orbit-overview/shell.qml", entries)
        for key, source in entries.items():
            self.assertNotIn("usage.json", key)
            self.assertNotIn("hotspot.json", key)
            if source.suffix != ".ttf":
                self.assertNotIn("/home/", source.read_text())
