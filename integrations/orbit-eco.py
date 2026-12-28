#!/usr/bin/python3
"""Battery-only widget throttling and one-shot battery diagnostics for the Vivobook."""
from pathlib import Path
import json, os, subprocess as sp, sys, tempfile, time, statistics, hashlib

def qt_tool(name):
    # The copied device helper only needs the resolver during patch installation.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    try:
        from orbit_platform import qt_tool as resolve
        return resolve(name)
    finally:
        sys.path.pop(0)

Q=Path.home()/'.config/quickshell/desktop-widget-control/ui/DwcData.qml'
S=Path.home()/'.local/state/orbit-eco'
B=S/'backup.json'
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def put(path,data):
    with tempfile.NamedTemporaryFile(dir=path.parent,mode='w',delete=False) as f:
        f.write(data);f.flush();os.fsync(f.fileno())
    os.replace(f.name,path)
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def patch(src):
    def change(a,b):
        nonlocal src
        require(src.count(a)==1,'Unexpected widget version. No changes made.')
        src=src.replace(a,b)
    change('import Quickshell.Io\n','import Quickshell.Io\nimport Quickshell.Services.UPower\n')
    change('readonly property bool idle: paused || !DwcStore.shown','''readonly property bool idle: paused || !DwcStore.shown || DwcStore.orbitLocked
    // Respect slower user preferences and keep previews responsive.
    readonly property bool orbitSaving: UPower.onBattery && !DwcStore.editing''')
    for key,base in [('cpu',500),('mem',500),('net',500),('temp',1000),('disk',5000)]:
        change(f'Math.max({base}, root.interval("{key}"))',f'Math.max(root.orbitSaving ? {30000 if key=="disk" else 4000} : {base}, root.interval("{key}"))')
    return src
def status():
    return json.loads(sp.check_output(['qs','ipc','-c','desktop-widget-control','call','orbitPower','status'],text=True,timeout=3,stderr=sp.DEVNULL))
def install(action):
    require(not Q.is_symlink(),'Unexpected widget symlink')
    cur=Q.read_text()
    if B.exists():
        data=json.loads(B.read_text())
        require(digest(cur)==data['after'] or cur==data['before'],'Widget file changed since backup. Keeping your edits.')
        orig=data['before']
    else:
        require(action!='--undo','No eco backup.')
        orig=cur
    dest=orig if action=='--undo' else patch(orig)
    with tempfile.TemporaryDirectory() as d:
        f=Path(d)/Q.name;f.write_text(dest)
        sp.run([qt_tool("qmlcachegen"),'-o',str(f)+'c',str(f)],check=True)
    if action=='--check':print('Widget QML validated.');return
    if cur==dest:
        if action=='--undo':B.unlink()
        print('Widget file already in requested state.');return
    info=status()
    require(not info['editing'] and not info['locked'] and not info['manualPause'] and not info['hidden'],'Close the editor and resume widgets before applying.')
    S.mkdir(mode=0o700,parents=True,exist_ok=True)
    if not B.exists():put(B,json.dumps(dict(before=orig,after=digest(dest))))
    require(Q.read_text()==cur,'Widget file changed during install.')
    put(Q,dest)
    try:
        for _ in range(12):
            time.sleep(.5)
            try:
                if status()['total']==info['total']:break
            except (sp.SubprocessError,ValueError,KeyError):pass
        else:raise RuntimeError('Widget service did not respond.')
    except BaseException:
        if Q.read_text()==dest:put(Q,cur)
        raise
    if action=='--undo':B.unlink()
    print('Widget settings restored.' if action=='--undo' else 'Battery widget policy installed. Original rates on AC.')
def read(p):return p.read_text().strip()
def camera():
    for dev in Path('/sys/bus/usb/devices').glob('*'):
        try:
            if [read(dev/k) for k in ('idVendor','idProduct','removable')]==['3277','0060','fixed']:return dev
        except OSError:pass
def processes():
    res={}
    for p in Path('/proc').glob('[0-9]*'):
        try:
            if p.stat().st_uid!=os.getuid(): continue
            a,b=(p/'stat').read_text(errors='replace').rsplit(')',1)
            fields=b.split()
            name=a.split('(',1)[1]
            if name in ('qs','quickshell'):
                args=(p/'cmdline').read_bytes()
                if b'desktop-widget-control' in args:name='qs (widgets)'
                elif b'caelestia' in args:name='qs (Caelestia)'
            res[(p.name,fields[19],name)]=int(fields[11])+int(fields[12])
        except (OSError,IndexError,ValueError):continue
    return res
def measure(dev):
    bat=Path('/sys/class/power_supply/BAT0')
    from collections import Counter
    watts=[]
    before=processes()
    start=time.monotonic()
    gt=Path('/sys/class/drm/card1/device/tile0/gt0/gtidle/idle_residency_ms')
    g=int(read(gt)) if gt.exists() else None
    print('Sampling for 20 seconds. Keep your workload steady.',flush=True)
    for i in range(20):
        if read(bat/'status')!='Discharging':break
        watts.append(int(read(bat/'current_now'))*int(read(bat/'voltage_now'))/1e12)
        time.sleep(1)
    if watts:print('Mean battery draw %.2f W over %d seconds'%(statistics.mean(watts),len(watts)))
    if watts:
        elapsed=time.monotonic()-start
        totals=Counter()
        for key,val in processes().items():
            if key in before:totals[key[2]]+=(val-before[key])*100/os.sysconf('SC_CLK_TCK')/elapsed
        print('CPU (% of one core):',', '.join(f'{name} {v:.1f}%' for name,v in totals.most_common(8)))
        if g is not None:print('GPU idle: %.1f%%'%((int(read(gt))-g)/(10*elapsed)))
    if dev:print('Camera:',read(dev/'power/runtime_status'))
if __name__=='__main__':
    try:
        require(os.getuid()!=0,'Run as your desktop user.')
        action=sys.argv[1] if len(sys.argv)>1 else '--apply'
        require(action in ('--apply','--check','--undo','--measure'),'Invalid option')
        if action!='--measure':install(action)
        if action not in ('--check','--undo'):
            dev=camera()
            measure(dev)
    except (OSError,RuntimeError,sp.SubprocessError,ValueError) as e:sys.exit(str(e))
