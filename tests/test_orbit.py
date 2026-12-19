# SPDX-License-Identifier: GPL-3.0-only
"""All file writes are confined to a disposable home."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from tempfile import TemporaryDirectory
base = TemporaryDirectory()
os.environ["HOME"] = base.name
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import orbit as o


class Project(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = o.setup()

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        home = Path(temp.name)
        cfg = home / ".config"
        env = patch.multiple(o, CFG=cfg, STATE=home/"state", APP=home/"app",
                             HOME=home, WALL=home/"wall")
        env.start()
        self.addCleanup(env.stop)
        o.atomic(cfg/o.FILES["j"], '{"example":{"retain":42}}\n')

    def full(self):
        for path,text in {
            o.FILES["u"]:"-- manual Lua\n",
            o.FILES["v"]:"return {}\n",
            o.FILES["g"]:"-- no custom swipe hooks\n",
            "hypr/variables.lua":'return {kbTerminal="SUPER + T",kbGoToWs="SUPER"}',
            "hypr/hyprland.lua":"-- test",
            "hypr/hyprland/keybinds.lua":"create_bind(vars.kbTerminal, fn)\ncreate_bind(vars.kbGoToWs,fn)",
        }.items(): o.atomic(o.CFG/path,text)
        return o.read_settings()

    def test_snapshot_matches_fields(self):
        data=o.load_preset()
        self.assertEqual(len(data['settings']),319)
        self.assertEqual(len(o.fields),336)
        for key,x in data["settings"].items():
            self.assertIn(key,o.fields)
            c=o.fields[key][4]
            if isinstance(c,tuple): self.assertTrue(c[0]<=x<=c[1],key)
            self.assertFalse(key.startswith(('start.','j.paths.','j.lock.enable','j.lock.trigger')))
            self.assertNotIn(key,{o.CUSTOM,'live.video','live.battery','j.services.weatherLocation'})
        self.assertEqual(data["appShortcuts"],{"obsidian":"SUPER + O","chatgpt":"SUPER + B"})

    def test_tamper(self):
        p=o.HOME/"bad.json"
        p.write_text('{}')
        with patch.object(o,"preset_file",return_value=p):
            with self.assertRaisesRegex(ValueError,"versions differ"): o.load_preset()

    def test_shell_only_round_trip(self):
        raw=o.read_settings()
        self.assertEqual(set(raw),{'j'})
        v=o.values(raw)
        self.assertEqual(len(v),68)
        changes,skips=o.preset_plan(raw,v,o.load_preset())
        self.assertIn('snapStrength',skips)
        self.assertTrue(changes)
        self.assertEqual(o.render(raw,{}),raw)
        out=o.render(raw,changes)
        self.assertEqual(json.loads(out['j'])['example']['retain'],42)
        o.commit(raw,out,live=False)
        self.assertEqual(o.read(),out)
        self.assertEqual(o.preset_plan(out,o.values(out),o.load_preset())[0],{})
        snapshot=next((o.STATE/'history').iterdir())
        o.commit(out,o.restore_data(snapshot,out),live=False)
        self.assertEqual(o.read(),raw)

    def test_concurrent_edit(self):
        raw=o.read()
        out=o.render(raw,{'j.bar.persistent':False})
        o.atomic(o.CFG/o.FILES["j"],'{"other":true}')
        with self.assertRaisesRegex(ValueError,"elsewhere"): o.commit(raw,out)
        self.assertEqual(o.read()["j"],'{"other":true}')

    def test_linked_file(self):
        out=o.HOME/"outside"
        out.write_text('{"keep":1}')
        p=o.CFG/o.FILES['j']
        p.unlink()
        p.symlink_to(out)
        with self.assertRaisesRegex(ValueError,"symbolic"):
            o.commit(o.read(),{'j':'{}'},live=False)
        self.assertEqual(out.read_text(),'{"keep":1}')

    def test_stock_lua(self):
        raw=self.full()
        v=o.values(raw)
        self.assertNotIn('sensitivity',v)
        self.assertNotIn('snapStrength',v)
        self.assertNotIn('idle.lock',v)
        changes={'general.layout':'scrolling','windowGapsIn':0,'column_width':0.55,
                 'terminal':'ptyxis --new-window','windowBorderSize':2}
        out=o.render(raw,changes)
        self.assertTrue(out['u'].startswith(raw['u']))
        self.assertNotIn('{,',out['v'])
        self.assertIn('scrolling={column_width=0.55}',out['u'])
        self.assertEqual(o.values(out),v|changes)
        self.assertEqual(o.render(out,{}),out)

    def test_pending_conflict(self):
        raw=self.full()
        with self.assertRaisesRegex(ValueError,'already'):
            o.check_shortcuts(raw,{'kbTerminal':'SUPER + 1'},o.values(raw)|{'kbTerminal':'SUPER + 1'},live={})
        self.assertFalse(o.key_search('Super+2','CTRL + SUPER + 2'))
        self.assertTrue(o.key_search('Super+Ctrl+Right','CTRL + SUPER + Right'))

    def test_gui_preview_discard(self):
        before=o.read()
        w=o.Orbit()
        try:
            self.assertEqual(w.selected,'Presets')
            self.assertNotIn('Shortcuts',w.nav)
            for name in w.nav:
                w.select(name)
                self.app.processEvents()
            w.select("Presets")
            buttons=w.canvas.findChildren(o.QPushButton)
            next(b for b in buttons if b.text().startswith('Review (')).click()
            next(b for b in buttons if b.text()=='Stage selected').click()
            self.assertTrue(w.diff())
            self.assertEqual(o.read(),before)
            w.discard()
            self.assertFalse(w.diff())
            self.assertEqual(o.read(),before)
        finally:
            w.discard()
            w.close()

    def test_copy_installs_matching_preset(self):
        o.install()
        self.assertTrue((o.APP/'orbit.py').exists())
        self.assertEqual(o.preset_file().read_bytes(),(o.APP/'presets/chandru.json').read_bytes())
        self.assertFalse((o.CFG/'quickshell/orbit-overview/shell.qml').exists())

if __name__=='__main__':
    unittest.main()
