# SPDX-License-Identifier: GPL-3.0-only
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import screen_time as time
import workspace_motion as motion


class Desktop(unittest.TestCase):
    def test_history_export_is_private_and_exclusive(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(time, "STATE", Path(folder)):
            usage = {"2026-01-01": {"hours": [0]*24, "apps": {}}}
            (time.STATE/"usage.json").write_text(json.dumps(usage))
            out = time.STATE/"export.json"
            time.export_history(out)
            self.assertEqual(json.loads(out.read_text()), usage)
            self.assertEqual(out.stat().st_mode & 0o077, 0)
            with self.assertRaises(FileExistsError):
                time.export_history(out)

    def test_overview_features(self):
        qml = motion.TEMPLATE.read_text()
        self.assertIn("function prepareWorkspace()", qml)
        self.assertIn("function nearest(px,py)", qml)
        self.assertIn("lane.followPoint", qml)
        self.assertIn("root.workspaceKey(root.spaces[index])", qml)
        custom = qml+"// keep edits"
        self.assertTrue(motion.render(custom, 3).endswith("// keep edits"))

    def test_controls_roundtrip(self):
        import orbit
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d)
            qml = cfg/"quickshell/orbit-overview/shell.qml"
            qml.parent.mkdir(parents=True)
            qml.write_text(motion.TEMPLATE.read_text())
            settings = {"u": "-- manual\n"}
            w = SimpleNamespace(dirty=lambda:False,shell_only=False,ask=lambda _:True,reload=lambda _:None)
            studio = SimpleNamespace(o=orbit,w=w)
            with patch.multiple(orbit, CFG=cfg, read_settings=lambda:dict(settings),
                                live_keys=lambda:{}, commit=lambda a,b:settings.update(b)):
                motion.controls(studio)
                self.assertEqual(len(orbit.extract_shortcuts(settings["u"])[1]),2)
                with self.assertRaises(ValueError):
                    motion.controls(studio)
                motion.controls(studio,True)
                self.assertEqual(settings["u"],"-- manual\n")

    def test_incompatible_shell(self):
        with self.assertRaises(SystemExit):
            time.build(["custom shell","custom dashboard",None,None])
