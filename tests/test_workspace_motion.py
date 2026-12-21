# SPDX-License-Identifier: GPL-3.0-only
import tempfile
import unittest
from pathlib import Path

import orbit
import workspace_motion as motion


class MotionTests(unittest.TestCase):
    def test_all_styles_and_controls(self):
        source = orbit.MATERIAL_QML
        for style in range(1,6):
            source = motion.render(source,style)
            self.assertEqual(motion.current(source),style)
            self.assertEqual(source.count(motion.MARK),1)
            self.assertNotIn('ScreencopyView',source)
            self.assertNotIn('captureSource:',source)
            self.assertIn('root.choose(lane.modelData,slotItem.modelData)',source)
            self.assertIn('body.drop(mapToItem',source)
            self.assertIn('lanes.itemAt(selected)',source)
            self.assertIn('rows.across ? p.x',source)
            self.assertEqual(motion.render(source,style),source)

    def test_bad_inputs(self):
        for style in [0,6,-1]:
            with self.assertRaises(ValueError):
                motion.render(orbit.MATERIAL_QML,style)
        with self.assertRaises(ValueError):
            motion.render('unrelated shell',5)

    def test_restore_and_conflict(self):
        with tempfile.TemporaryDirectory() as temp:
            state = Path(temp)
            path = state/'shell.qml'
            for initial in [None,orbit.MATERIAL_QML]:
                if initial:
                    path.write_text(initial)
                motion.apply(path,state,5,orbit.MATERIAL_QML,initial)
                motion.apply(path,state,2,orbit.MATERIAL_QML,path.read_text())
                new = path.read_text()
                self.assertEqual(motion.current(new),2)
                path.write_text(new+'// custom')
                for expected,style in [(new,3),(path.read_text(),0)]:
                    with self.assertRaises(ValueError):
                        motion.apply(path,state,style,orbit.MATERIAL_QML,expected)
                path.write_text(new)
                motion.apply(path,state,0,orbit.MATERIAL_QML,new)
                self.assertEqual(path.read_text() if path.exists() else None,initial)
