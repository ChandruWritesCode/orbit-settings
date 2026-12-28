#!/usr/bin/python3
# SPDX-License-Identifier: GPL-3.0-only
"""Local update with a verified per-file backup. No desktop settings are applied."""
import argparse, datetime, hashlib, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
os.umask(0o077)
ROOT=Path(__file__).resolve().parent
HOME=Path.home()
APP=HOME/".local/share/orbit-settings"
HISTORY=HOME/".local/state/orbit-settings/install-history"
DESKTOP=HOME/".local/share/applications/orbit-settings.desktop"
PAYLOAD=("orbit.py","orbit_platform.py","studio.py","workspace_motion.py","overview.qml","screen_time.py","presets/chandru.json","presets/widget-layout.json","presets/shell-extras.json",
         "docs/caelestia-2.5.json","docs/MODULES.md","docs/STUDIO.md","LICENSE")
from desktop_import import files as desktop_files
PAYLOAD += ("desktop_import.py", "desktop.json") + tuple(
    str(source.relative_to(ROOT)) for _, source in desktop_files())
DEST={name:APP/name for name in PAYLOAD+("orbit.png",)}|{"launcher":DESKTOP}
def hashfile(p):
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
def write(path,content):
    if path.is_symlink():raise RuntimeError("Refusing to overwrite a link at "+str(path))
    if content is None:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        f.write(content)
    os.replace(f.name,path)
def check_targets():
    for p in list(DEST.values())+[HISTORY/"manifest"]:
        if any(i.is_symlink() for i in [p,*p.parents] if i.is_relative_to(HOME)):
            raise RuntimeError("Use an ordinary installation directory. Linked path found at "+str(p))
        if p.exists() and not p.is_file():raise RuntimeError("Expected a file at "+str(p))
def preflight():
    from orbit_platform import dependency_hint, distro, qt_tool
    print(distro().get("PRETTY_NAME", "Linux"), "·", sys.executable, flush=True)
    try:
        from PyQt6 import QtCore, QtGui, QtWidgets
    except ImportError as error:
        raise RuntimeError(f"{error}\n{dependency_hint()}") from error
    for name in ("qmlcachegen", "qmlformat"):
        try:
            print(name, qt_tool(name))
        except RuntimeError as error:
            print("Optional QML editing:", error)
    if not (HOME/".config/caelestia/shell.json").is_file():
        raise RuntimeError("Save a setting in Caelestia first to create ~/.config/caelestia/shell.json.")
    for name in PAYLOAD:
        if not (ROOT/name).is_file():raise RuntimeError("Missing "+name+". Extract the whole project and retry.")
    env=dict(os.environ,QT_QPA_PLATFORM="offscreen",PYTHONDONTWRITEBYTECODE="1")
    source="""import orbit as o, workspace_motion, screen_time
assert workspace_motion.current(workspace_motion.render(o.MATERIAL_QML, 5)) == 5
o.load_preset()
o.Studio.start_routine=lambda self: None
app=o.setup()
w=o.Orbit()
w.select('Studio')
w.show()
app.processEvents()
assert not w.dirty()
assert o.render(w.raw,{})==w.raw
print("Configuration readable ·",len(w.current),"available fields ·",len(w.nav),"pages")
w.close()
"""
    subprocess.run([sys.executable,"-B","-c",source],cwd=ROOT,env=env,timeout=30,check=True)
def replace(contents):
    previous={k:p.read_bytes() if p.exists() else None for k,p in DEST.items()}
    done=[]
    try:
        for k,data in contents.items():
            write(DEST[k],data);done.append(k)
        for k,data in contents.items():
            if (DEST[k].read_bytes() if DEST[k].is_file() else None)!=data:
                raise RuntimeError("Verification failed for "+k)
    except BaseException:
        for k in reversed(done):write(DEST[k],previous[k])
        raise
def install():
    preflight()
    contents={k:(ROOT/k).read_bytes() for k in PAYLOAD}
    with tempfile.TemporaryDirectory() as temp:
        d=Path(temp)
        env=dict(os.environ,HOME=temp,QT_QPA_PLATFORM="offscreen",PYTHONDONTWRITEBYTECODE="1")
        cfg=d/".config/caelestia/shell.json"
        write(cfg,b"{}\n")
        proc=subprocess.run([sys.executable,"-B",str(ROOT/"orbit.py"),"--install-only","--shell-only"],
                            cwd=ROOT,env=env,capture_output=True,text=True,timeout=25)
        if proc.returncode:raise RuntimeError(proc.stderr[-1000:])
        contents["orbit.png"]=(d/".local/share/orbit-settings/orbit.png").read_bytes()
        contents["launcher"]=(d/".local/share/applications/orbit-settings.desktop").read_text().replace(str(d),str(HOME)).encode()
    if all(p.is_file() and p.read_bytes()==contents[k] for k,p in DEST.items()):
        print("Orbit Studio is already installed.");return
    saved=HISTORY/datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    for k,p in DEST.items():
        if p.is_file():write(saved/k,p.read_bytes())
    manifest={k:{"before":hashfile(saved/k),"after":hashlib.sha256(v).hexdigest()} for k,v in contents.items()}
    write(saved/"manifest.json",json.dumps(manifest).encode())
    replace(contents)
    write(saved/"complete",b"ok\n")
    print("Orbit Studio installed. No desktop preferences applied.\nBackup",saved)
def undo():
    folder=next((p for p in sorted(HISTORY.glob("*"),reverse=True) if (p/"complete").is_file()),None)
    if not folder:raise RuntimeError("No installed update to undo.")
    manifest=json.loads((folder/"manifest.json").read_text())
    if set(manifest)!=set(DEST):raise RuntimeError("Backup belongs to another installer version.")
    for k,p in DEST.items():
        if hashfile(p)!=manifest[k]["after"] or hashfile(folder/k)!=manifest[k]["before"]:
            raise RuntimeError("Changed files found. No rollback attempted. Check "+str(p))
    replace({k:((folder/k).read_bytes() if manifest[k]["before"] else None) for k in DEST})
    (folder/"complete").rename(folder/"restored")
    print("Previous Orbit app restored. Use Backups inside Orbit for settings changes.")
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group()
    for arg in ("--check","--undo"):group.add_argument(arg,action="store_true")
    parser.add_argument("--open",action="store_true")
    args=parser.parse_args()
    if os.getuid()==0:raise RuntimeError("Run as your desktop user, without sudo.")
    check_targets()
    if args.undo:undo();return
    if args.check:preflight();return
    install()
    if args.open:os.execv(sys.executable,[sys.executable,str(APP/"orbit.py"),"--studio"])
if __name__=="__main__":
    try:main()
    except Exception as e:sys.exit("Orbit installer stopped. "+str(e))
