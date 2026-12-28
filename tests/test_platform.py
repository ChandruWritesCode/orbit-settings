# SPDX-License-Identifier: GPL-3.0-only
import os
import unittest
from unittest.mock import patch

import orbit_platform as host


class PlatformTests(unittest.TestCase):
    def test_dependency_guidance(self):
        for data, command in [({"ID": "arch"}, "pacman"), ({"ID_LIKE": "arch"}, "pacman"),
                              ({"ID": "fedora"}, "dnf"), ({"ID_LIKE": "debian"}, "apt"),
                              ({}, "PyQt6")]:
            with patch.object(host, "distro", return_value=data):
                self.assertIn(command, host.dependency_hint())

    @patch.dict(os.environ, {}, clear=True)
    def test_qt_layouts(self):
        for path in ("/usr/lib/qt6/libexec/qmlcachegen", "/usr/lib/qt6/bin/qmlformat",
                     "/usr/lib64/qt6/libexec/qmlcachegen", "qmlformat6", "qmlcachegen"):
            with self.subTest(path=path), patch.object(host.shutil, "which",
                    side_effect=lambda candidate: path if candidate == path else None):
                self.assertEqual(host.qt_tool("qmlformat" if "format" in path else "qmlcachegen"), path)

    @patch.dict(os.environ, {}, clear=True)
    def test_missing_tool_and_override(self):
        with patch.object(host.shutil, "which", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "Missing Qt 6"):
                host.qt_tool("qmlcachegen")
        os.environ["ORBIT_QMLCACHEGEN"] = "/custom/qt/qmlcachegen"
        with patch.object(host.shutil, "which", side_effect=lambda p: p):
            self.assertEqual(host.qt_tool("qmlcachegen"), "/custom/qt/qmlcachegen")
