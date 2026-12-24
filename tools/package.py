# SPDX-License-Identifier: GPL-3.0-only
"""Generate the source archive and standalone installer in the parent directory."""
import zipfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
files=[root/n for n in ('orbit.py','studio.py','workspace_motion.py','overview.qml','screen_time.py','install.py','LICENSE','README.md','CONTRIBUTING.md','.gitignore')]
for folder in ['tools','tests','docs','presets','integrations']:
    files.extend(sorted(p for p in (root/folder).iterdir() if p.is_file() and
                        not p.is_symlink() and p.suffix in {'.py','.in','.md','.png','.html','.json'}))
main="""# SPDX-License-Identifier: GPL-3.0-only
import sys,os,zipfile,subprocess,tempfile
from pathlib import Path
args=sys.argv[1:]
launch='--open' in args and not {'--check','--undo','--help','-h'}.intersection(args)
with tempfile.TemporaryDirectory(prefix='orbit-installer-') as d:
    with zipfile.ZipFile(sys.argv[0]) as z:
        for name in z.namelist():
            if name.startswith('orbit-settings/') and '..' not in Path(name).parts:
                z.extract(name,d)
    result=subprocess.run([sys.executable,'-B',str(Path(d)/'orbit-settings/install.py'),*[x for x in args if x!='--open']])
    if result.returncode:sys.exit(result.returncode)
if launch:os.execv(sys.executable,[sys.executable,str(Path.home()/'.local/share/orbit-settings/orbit.py'),'--studio'])
"""
for name in ['Orbit-Settings.zip','Orbit-Installer.pyz']:
    with zipfile.ZipFile(root.parent/name,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for f in files:z.write(f,'orbit-settings/'+str(f.relative_to(root)))
        if name.endswith('pyz'):z.writestr('__main__.py',main)
    with zipfile.ZipFile(root.parent/name) as z: assert z.testzip() is None
    print(name,len(files),'project files')
