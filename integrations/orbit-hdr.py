#!/usr/bin/python3
"""Add a reversible eDP-1 HDR control to the local Caelestia utilities card."""
import fcntl, hashlib, json, os, re, shutil, subprocess as sp, sys, tempfile, time
from pathlib import Path

def qt_tool(name):
    # The copied device helper only needs the resolver during patch installation.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    try:
        from orbit_platform import qt_tool as resolve
        return resolve(name)
    finally:
        sys.path.pop(0)

HOME=Path.home()
STATE=HOME/'.local/state/orbit-hdr'
APP=STATE/'hdr.py'
UI=HOME/'.config/quickshell/caelestia/modules/utilities/Content.qml'
GUI=HOME/'.config/hypr/hyprland-gui.lua'
BACK=STATE/'Content.original'
META=STATE/'installed.json'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def run(*args,timeout=6):
    p=sp.run(args,text=True,capture_output=True,timeout=timeout)
    need(p.returncode==0,(p.stderr or p.stdout or args[0]+' failed').strip()[-350:])
    return p.stdout.strip()
def atomic(p,b):
    need(not p.is_symlink(),'Refusing to overwrite a symlink at '+str(p))
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as temp:
        temp.write(b)
        temp.flush()
        os.fsync(temp.fileno())
    os.replace(temp.name,p)
def sha(b):return hashlib.sha256(b).hexdigest()
def notify(msg):
    print(msg,file=sys.stderr)
    if shutil.which('notify-send'):
        sp.run(['notify-send','-a','Caelestia','HDR · eDP-1',msg],timeout=4)
def field(b):
    blocks=[m for m in re.finditer(rb'(?ms)^\s*hl\.monitor\s*\(\s*\{([^{}]*)\}\s*\)',b)
            if re.search(rb'\boutput\s*=\s*"eDP-1"',m[1])]
    need(len(blocks)==1,'Expected one built-in eDP-1 monitor rule in HyprMod.')
    m=blocks[0]
    need(re.search(rb'\bbitdepth\s*=\s*10\b',m[1]) and not re.search(rb'\bicc\s*=',m[1]),'Expected the original 10-bit display rule without an ICC override.')
    hits=list(re.finditer(rb'(?m)^\s*cm\s*=\s*"(srgb|hdr)"',m[1]))
    need(len(hits)==1,'Expected an sRGB or HDR colour setting for eDP-1.')
    return tuple(m.start(1)+i for i in hits[0].span(1))
def mode(b):
    a,z=field(b)
    return b[a:z].decode()
def change(b,target):
    a,z=field(b)
    return b[:a]+target.encode()+b[z:]
def panel():
    rows=json.loads(run('hyprctl','-j','monitors'))
    row=next((r for r in rows if r.get('name')=='eDP-1'),None)
    need(row is not None,'The laptop panel is inactive.')
    return row
def live(row):
    value=str(row.get('colorManagementPreset','')).lower().strip().removeprefix('cm_')
    if value.startswith('hdr'):return 'hdr'
    if value in ('srgb','s-rgb'):return 'srgb'
    raise ValueError('Unrecognized live colour preset '+value+'. No switch attempted.')
def geometry(row):
    return tuple(row.get(k) for k in ('width','height','scale','x','y','transform'))+(round(row.get('refreshRate',0),1),)
def reload_display():
    out=run('hyprctl','reload')
    need(out.lower() in ('ok',''),out)
def wait_mode(wanted,geo):
    for _ in range(28):
        time.sleep(.18)
        try:
            r=panel()
            if live(r)==wanted and geometry(r)==geo and r.get('dpmsStatus',True):return
        except (ValueError,sp.TimeoutExpired):pass
    raise ValueError('Display mode could not be confirmed.')
LIGHT=Path('/sys/class/backlight/intel_backlight')
SERVICE=UI.parents[2]/'services/Brightness.qml'
LIGHTBACK=STATE/'Brightness.original'
def read_level():
    return int((LIGHT/'brightness').read_text())
def set_level(raw):
    maximum=int((LIGHT/'max_brightness').read_text())
    target=max(1,min(maximum,raw))
    for command in [('brightnessctl','-q','-d','intel_backlight','set',str(target)),
                    ('busctl','--system','call','org.freedesktop.login1','/org/freedesktop/login1/session/auto',
                     'org.freedesktop.login1.Session','SetBrightness','ssu','backlight','intel_backlight',str(target))]:
        try:
            run(*command,timeout=2)
            for _ in range(5):
                time.sleep(.04)
                if abs(read_level()-target)<=1:return
        except (OSError,ValueError,sp.TimeoutExpired):pass
    raise ValueError('The Intel backlight did not accept the requested level. Check the active desktop session.')
def restore_level(level):
    time.sleep(.35)
    set_level(level)
    time.sleep(.3)
    need(abs(read_level()-level)<=2,'The display reset its brightness.')
SDR=STATE/'sdr-level'
MARK=re.compile(rb'(?m)^    sdrbrightness = [0-9.]+, -- Orbit HDR\n')
DIM=STATE/'hdr-percent'
def balance():
    try:return max(80,min(180,int((STATE/'balance').read_text())))
    except (OSError,ValueError):return 135

def balanced(b,pct):
    need(80<=pct<=180,'Desktop balance must be 80–180%.')
    b=MARK.sub(b'',b)
    a,z=field(b)
    need(mode(b)=='hdr','Turn on HDR first.')
    block=b[b.rfind(b'hl.monitor',0,a):b.index(b'}',z)]
    need(b'sdrbrightness' not in block,'Existing custom SDR brightness setting preserved.')
    pos=b.index(b'\n',z)+1
    return b[:pos]+f'    sdrbrightness = {pct/100:.3f}, -- Orbit HDR\n'.encode()+b[pos:]

def set_balance(pct):
    current=GUI.read_bytes()
    updated=balanced(current,pct)
    row=panel()
    need(live(row)=='hdr','HDR is off.')
    geo=geometry(row)
    need(GUI.read_bytes()==current,'Monitor settings changed. Retry.')
    atomic(GUI,updated)
    try:
        reload_display()
        wait_mode('hdr',geo)
        need(run('hyprctl','configerrors').strip().lower() in ('','ok','[]','no config errors','no config errors.'),'Hyprland rejected desktop balance.')
        atomic(STATE/'balance',str(pct).encode())
    except BaseException:
        if GUI.read_bytes()==updated:
            atomic(GUI,current)
            reload_display()
        raise
    finally:sync_shell()

def level_text():
    if mode(GUI.read_bytes())=='hdr':
        try:pct=int(DIM.read_text())
        except (OSError,ValueError):pct=100
        return f'hdr {balance()} c {max(1,min(100,pct))} 100'
    return f'sdr b c {read_level()} {int((LIGHT/"max_brightness").read_text())}'
def sync_shell():
    try:run('qs','ipc','-c','caelestia','call','brightness','orbitSync',timeout=2)
    except (ValueError,OSError,sp.TimeoutExpired):pass
def update_service(b):
    s=b.decode()
    def sub(old,new):
        nonlocal s
        need(s.count(old)==1,'Unexpected brightness service. No edits made.')
        s=s.replace(old,new)
    sub('import Quickshell.Io','import Quickshell.Io\nimport Quickshell.Wayland')
    sub('        target: "brightness"','''        function orbitStatus(): string {
            const m = root.getMonitor("eDP-1");
            if (!m) return "Panel inactive";
            return (m.orbitHdr ? "HDR software" : "SDR hardware") + " " + Math.round(m.brightness*100) + "%";
        }
        function orbitSync(): void {
            const m = root.getMonitor("eDP-1");
            if (m) m.initBrightness();
        }
        target: "brightness"''')
    sub('return monitors.find(m => Hypr.monitorFor(m.modelData)?.focused);','return monitors.find(m => Hypr.monitorFor(m.modelData)?.focused) ?? (monitors.length === 1 ? monitors[0] : null);')
    sub('readonly property bool isDdc: ddcInfo !== null','''readonly property bool isIntelPanel: modelData.name === "eDP-1"
        readonly property bool isDdc: !isIntelPanel && ddcInfo !== null''')
    sub('        property real queuedBrightness: NaN','''        property real queuedBrightness: NaN
        property bool orbitHdr: false
        readonly property FileView orbitConfig: FileView {
            path: monitor.isIntelPanel ? @GUI@ : ""
            watchChanges: monitor.isIntelPanel
            onFileChanged: {
                reload();
                monitor.orbitRefresh.restart();
            }
        }
        readonly property Timer orbitRefresh: Timer {
            interval: 200
            onTriggered: monitor.initBrightness()
        }
        readonly property Timer orbitSave: Timer {
            interval: 200
            onTriggered: Quickshell.execDetached(["/usr/bin/python3", @HELPER@, "--save", String(Math.round(monitor.orbitLevel * 100))])
        }
        property real orbitLevel: 1.0
        property int orbitBalance: 135
        readonly property PanelWindow orbitShade: PanelWindow {
            screen: monitor.modelData
            visible: monitor.isIntelPanel && monitor.orbitHdr && monitor.orbitLevel < 0.999
            anchors { top: true; bottom: true; left: true; right: true }
            exclusionMode: ExclusionMode.Ignore
            WlrLayershell.namespace: "orbit-hdr-dimmer"
            WlrLayershell.layer: WlrLayer.Overlay
            WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
            mask: Region {}
            color: "transparent"
            Rectangle {
                anchors.fill: parent
                color: Qt.rgba(0, 0, 0, Math.min(0.90, 1 - Math.pow(monitor.orbitLevel, 1.4)))
            }
        }'''.replace('@GUI@',json.dumps(str(GUI))).replace('@HELPER@',json.dumps(str(APP))))
    sub('                    if (monitor.isAppleDisplay) {','''                    if (monitor.isIntelPanel) {
                        const parts = text.trim().split(" ");
                        if (parts.length !== 5) return;
                        const fraction = Number(parts[3]) / Number(parts[4]);
                        if (!isFinite(fraction)) return;
                        if (parts[0] === "hdr") {
                            monitor.orbitBalance = Number(parts[1]);
                            if (!monitor.orbitSave.running) monitor.orbitLevel = fraction;
                            monitor.brightness = monitor.orbitLevel;
                            monitor.orbitHdr = true;
                        } else if (parts[0] === "sdr") {
                            monitor.orbitHdr = false;
                            monitor.brightness = fraction;
                        }
                        return;
                    }
                    if (monitor.isAppleDisplay) {''')
    sub('monitor.brightness = parseInt(cur) / parseInt(max);','''const level = parseInt(cur) / parseInt(max);
                        if (isFinite(level)) monitor.brightness = level;''')
    sub('            const rounded = Math.round(value * 100);','''            if (!isFinite(value)) return;
            if (isIntelPanel && orbitHdr) {
                orbitLevel = Math.max(0.01, value);
                brightness = orbitLevel;
                orbitSave.restart();
                return;
            }
            const rounded = Math.round(value * 100);''')
    sub('            if (isAppleDisplay)\n                initProc.command', '''            if (isIntelPanel)
                initProc.command = ["/usr/bin/python3", @HELPER@, "--read"];
            else if (isAppleDisplay)
                initProc.command'''.replace('@HELPER@',json.dumps(str(APP))))
    return s.encode()

def apply(target,old):
    current=GUI.read_bytes()
    need(mode(current)==live(old),'HyprMod and the live display differ. Reload your display configuration first.')
    if target==mode(current):return
    if target=='hdr':
        need(old.get('hardwareDetails',{}).get('hdr') is not False,'Hyprland reports HDR unavailable on eDP-1.')
    need(run('hyprctl','configerrors').strip().lower() in ('','ok','[]','no config errors','no config errors.'),'Resolve Hyprland configuration errors before switching HDR.')
    level=read_level()
    updated=change(MARK.sub(b'',current),target)
    if target=='hdr':
        updated=balanced(updated,balance())
        atomic(SDR,str(level).encode())
    geo=geometry(old)
    atomic(STATE/'monitor.previous',current)
    need(GUI.read_bytes()==current,'Display configuration changed. Retry.')
    atomic(GUI,updated)
    try:
        reload_display()
        wait_mode(target,geo)
        if target=='srgb':restore_level(int(SDR.read_text()) if SDR.exists() else level)
        need(run('hyprctl','configerrors').strip().lower() in ('','ok','[]','no config errors','no config errors.'),'Hyprland reported a configuration error.')
        if target=='hdr' and not (STATE/'confirmed').exists():
            result=sp.run(['zenity','--question','--title=Orbit HDR','--text=Keep HDR on your laptop display? It will revert in 15 seconds.','--ok-label=Keep HDR','--cancel-label=Revert','--default-cancel','--timeout=15'],timeout=18)
            need(result.returncode==0,'HDR was not confirmed.')
            atomic(STATE/'confirmed',b'yes')
    except BaseException as e:
        need(GUI.read_bytes()==updated,'Another program edited the display settings. Check the backup in '+str(STATE))
        atomic(GUI,current)
        reload_display()
        wait_mode(mode(current),geo)
        if mode(current)=='srgb':restore_level(level)
        sync_shell()
        raise ValueError(str(e)+' Previous display mode restored.') from e
    sync_shell()
    try:
        for _ in range(8):
            time.sleep(.2)
            report=run('qs','ipc','-c','caelestia','call','brightness','orbitStatus',timeout=2)
            if ('HDR software' if target=='hdr' else 'SDR hardware') in report:
                notify(report if target=='hdr' else 'HDR off · '+report)
                return
    except (ValueError,OSError,sp.TimeoutExpired):pass
    notify('Display switched to '+target+'. Brightness sync unconfirmed. Run caelestia shell -rd')
def lock():
    f=(STATE/'switch.lock').open('a')
    fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
    return f

CHIP='''
                Rectangle {
                    id: hdrChip
                    anchors.right: parent.right
                    anchors.rightMargin: Tokens.padding.large
                    anchors.top: parent.top
                    anchors.topMargin: Math.max(3, Tokens.padding.large - 4)
                    width: 94
                    height: 28
                    radius: 14
                    z: 5
                    property int stateCode: -1
                    property int tries: 0
                    readonly property bool isHdr: stateCode === 10
                    readonly property bool busy: tries > 0 || stateCode === 11
                    readonly property string helper: @HELPER@
                    color: isHdr ? HdrTheme.Colours.palette.m3primary : HdrTheme.Colours.palette.m3surfaceContainerHighest
                    border.width: hdrMouse.containsMouse ? 1 : 0
                    border.color: HdrTheme.Colours.palette.m3outline
                    Behavior on color { ColorAnimation { duration: 170 } }
                    Accessible.role: Accessible.CheckBox
                    Accessible.name: "HDR on built-in display"
                    Accessible.checked: isHdr
                    Accessible.onPressAction: toggleHdr()
                    function refreshHdr() {
                        if (!hdrRead.running) hdrRead.running = true;
                    }
                    function toggleHdr() {
                        if (busy || hdrRead.running) return;
                        tries = 45;
                        HdrQs.Quickshell.execDetached(["/usr/bin/python3",helper,"--toggle"]);
                        hdrCheck.restart();
                    }
                    Component.onCompleted: refreshHdr()
                    HdrIo.Process {
                        id: hdrRead
                        command: ["/usr/bin/python3",hdrChip.helper,"--status"]
                        onExited: code => {
                            hdrChip.stateCode = code;
                            if (code === 11 && hdrChip.tries === 0) hdrChip.tries = 45;
                            if (code !== 11 && hdrChip.tries < 45) hdrChip.tries = 0;
                            if (hdrChip.tries > 0) hdrCheck.restart();
                        }
                    }
                    Timer {
                        id: hdrCheck
                        interval: 750
                        onTriggered: {
                            hdrChip.tries = Math.max(0,hdrChip.tries-1);
                            hdrChip.refreshHdr();
                        }
                    }
                    StyledText {
                        anchors.left: parent.left
                        anchors.leftMargin: 12
                        anchors.verticalCenter: parent.verticalCenter
                        text: hdrChip.busy ? "HDR…" : hdrChip.stateCode === 0 || hdrChip.isHdr ? "HDR" : "HDR ?"
                        color: hdrChip.isHdr ? HdrTheme.Colours.palette.m3onPrimary : HdrTheme.Colours.palette.m3onSurface
                        font.pixelSize: 13
                        font.weight: Font.DemiBold
                    }
                    Rectangle {
                        anchors.right: parent.right
                        anchors.rightMargin: 9
                        anchors.verticalCenter: parent.verticalCenter
                        width: 29; height: 16; radius: 8
                        color: hdrChip.isHdr ? HdrTheme.Colours.palette.m3onPrimary : HdrTheme.Colours.palette.m3outline
                        Rectangle {
                            width: 12; height: 12; radius: 6; y: 2
                            x: hdrChip.isHdr ? 15 : 2
                            color: hdrChip.isHdr ? HdrTheme.Colours.palette.m3primary : HdrTheme.Colours.palette.m3surface
                            Behavior on x { NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }
                        }
                    }
                    MouseArea {
                        id: hdrMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: hdrChip.toggleHdr()
                    }
                }
'''
BALANCE_ROW='''
        ColumnLayout {
            id: hdrControls
            Layout.fillWidth: true
            readonly property var panel: HdrTheme.Brightness.getMonitor("eDP-1")
            visible: panel?.orbitHdr ?? false
            spacing: 2
            RowLayout {
                Layout.fillWidth: true
                StyledText {
                    Layout.fillWidth: true
                    text: "HDR brightness"
                }
                StyledText { text: Math.round((hdrControls.panel?.brightness ?? 1)*100) + "%" }
            }
            HdrControls.Slider {
                Layout.fillWidth: true
                Accessible.name: "HDR screen brightness"
                from: 1; to: 100; stepSize: 1
                value: Math.round((hdrControls.panel?.brightness ?? 1)*100)
                onMoved: hdrControls.panel?.setBrightness(value/100)
            }
            RowLayout {
                Layout.fillWidth: true
                StyledText { Layout.fillWidth: true; text: "SDR apps in HDR" }
                StyledText { text: Math.round(balanceSlider.value) + "%" }
            }
            HdrControls.Slider {
                id: balanceSlider
                Layout.fillWidth: true
                Accessible.name: "SDR app brightness in HDR"
                from: 80; to: 180; stepSize: 5
                value: hdrControls.panel?.orbitBalance ?? 135
                enabled: !balanceWrite.running
                onMoved: balanceDelay.restart()
                onPressedChanged: if (!pressed) balanceDelay.restart()
            }
            Timer {
                id: balanceDelay
                interval: 300
                onTriggered: {
                    if (balanceSlider.pressed || !hdrControls.visible || balanceWrite.running) return;
                    const pct = Math.round(balanceSlider.value);
                    if (pct === hdrControls.panel.orbitBalance) return;
                    balanceWrite.command = ["/usr/bin/python3", @HELPER@, "--balance", String(pct)];
                    balanceWrite.running = true;
                }
            }
            HdrIo.Process {
                id: balanceWrite
                onExited: code => {
                    hdrControls.panel?.initBrightness();
                    if (code !== 0) balanceSlider.value = hdrControls.panel?.orbitBalance ?? 135;
                }
            }
        }
'''
def patch(b):
    text=b.decode()
    anchor='objectName: "utilitiesQuickToggles"'
    need(text.count(anchor)==1 and 'id: hdrChip' not in text,'Unexpected utilities layout.')
    end='    }\n\n    RecordingDeleteModal {'
    need(text.count(end)==1 and 'layout.spacing * Math.max(0, enabledCards - 1)' in text,'Unexpected utilities layout.')
    text=text.replace(end,BALANCE_ROW.replace('@HELPER@',json.dumps(str(APP)))+end).replace('layout.spacing * Math.max(0, enabledCards - 1)','(hdrControls.visible ? hdrControls.implicitHeight + layout.spacing : 0) + layout.spacing * Math.max(0, enabledCards - 1)')
    return text.replace('import QtQuick\n','import QtQuick\nimport QtQuick.Controls as HdrControls\nimport Quickshell as HdrQs\nimport Quickshell.Io as HdrIo\nimport qs.services as HdrTheme\n',1).replace(anchor,anchor+'\n'+CHIP.replace('@HELPER@',json.dumps(str(APP)))).encode()
def verify(b,gui):
    with tempfile.TemporaryDirectory() as t:
        q=Path(t)/'Content.qml'
        q.write_bytes(b)
        run(qt_tool("qmlcachegen"),'-o',str(q)+'c',str(q))
        lua=Path(t)/'test.lua'
        for target in ('srgb','hdr'):
            rule=change(MARK.sub(b'',gui),target)
            lua.write_bytes(balanced(rule,balance()) if target=='hdr' else rule)
            need('config ok' in run('Hyprland','--verify-config','-c',str(lua)).lower(),'Monitor validation failed')
def restart():
    run('caelestia','shell','-rd',timeout=24)
    for _ in range(28):
        time.sleep(.45)
        try:
            if 'nexus' in run('qs','ipc','-c','caelestia','show',timeout=3).lower():return
        except (ValueError,sp.TimeoutExpired):pass
    raise ValueError('Caelestia did not start.')
def install(arg):
    before=UI.read_bytes()
    gui=GUI.read_bytes()
    source=Path(__file__).read_bytes()
    if META.exists():
        meta=json.loads(META.read_text())
        original=BACK.read_bytes()
        need(sha(original)==meta['orig'] and sha(before)==meta['patched'],'Utilities changed since install. Original saved in '+str(STATE))
    else:
        need(arg!='--undo','No installed HDR switch.')
        original=before
        meta=dict(orig=sha(before),initial=mode(gui))
    after=original if arg=='--undo' else patch(original)
    verify(after,gui)
    prev_service=SERVICE.read_bytes()
    orig_service=prev_service
    if 'service' in meta:
        orig_service=LIGHTBACK.read_bytes()
        need(sha(prev_service)==meta['service'] and sha(orig_service)==meta['lightOrig'],'Brightness service changed. Existing files preserved.')
    service=orig_service if arg=='--undo' else update_service(orig_service)
    with tempfile.TemporaryDirectory() as d:
        t=Path(d)/'Brightness.qml'
        t.write_bytes(service)
        run(qt_tool("qmlcachegen"),'-o',str(t)+'c',str(t))
    if arg!='--undo':read_level()
    if arg=='--check':
        print('Both Hyprland modes and utilities QML passed validation.');return
    with lock():
        old=panel()
        if arg=='--undo' and mode(gui)!=meta['initial']:apply(meta['initial'],old)
        if arg!='--undo':
            need(live(old)==mode(gui),'Live display and HyprMod differ. Reload the display configuration first.')
            if mode(gui)=='hdr':
                need(GUI.read_bytes()==gui,'Display configuration changed. Retry.')
                clean=balanced(gui,balance())
                atomic(STATE/'before-dimmer.lua',gui)
                atomic(GUI,clean)
                try:
                    reload_display()
                    wait_mode('hdr',geometry(old))
                except BaseException:
                    if GUI.read_bytes()==clean:
                        atomic(GUI,gui)
                        reload_display()
                    raise
        if not META.exists():atomic(BACK,original)
        if 'service' not in meta and arg!='--undo':atomic(LIGHTBACK,orig_service)
        previous=APP.read_bytes() if APP.exists() else None
        if arg!='--undo':atomic(APP,source)
        need(UI.read_bytes()==before,'Utilities changed. Retry.')
        atomic(UI,after)
        try:
            atomic(SERVICE,service)
            restart()
            if arg!='--undo':
                expected='HDR software' if live(old)=='hdr' else 'SDR hardware'
                for _ in range(10):
                    status=run('qs','ipc','-c','caelestia','call','brightness','orbitStatus')
                    if expected in status:break
                    time.sleep(.25)
                need(expected in status,'Unexpected brightness mode: '+status)
                print(status)
            if arg=='--undo':
                META.unlink()
                APP.unlink(missing_ok=True)
                (STATE/'confirmed').unlink(missing_ok=True)
            else:
                meta.update(service=sha(service),lightOrig=sha(orig_service))
                meta['patched']=sha(after)
                atomic(META,json.dumps(meta).encode())
        except BaseException:
            atomic(SERVICE,prev_service)
            atomic(UI,before)
            if previous:atomic(APP,previous)
            if arg!='--undo' and mode(gui)=='hdr' and GUI.read_bytes()==clean:
                atomic(GUI,gui)
                reload_display()
            restart()
            raise
    print('Original controls restored.' if arg=='--undo' else 'HDR screen and SDR app controls installed. Display mode unchanged.')
def main(arg):
    need(os.getuid()!=0,'Run without sudo.')
    if arg!='--check':STATE.mkdir(mode=0o700,parents=True,exist_ok=True)
    if arg=='--read':
        print(level_text());return
    if arg=='--balance':
        with lock():set_balance(int(sys.argv[2]))
        return
    if arg=='--save':
        pct=int(sys.argv[2])
        need(1<=pct<=100,'Invalid brightness')
        atomic(DIM,str(pct).encode())
        return
    if arg in ('--toggle','--status','--sdr'):
        try:f=lock()
        except BlockingIOError:return 11
        old=panel()
        if arg=='--status':return 10 if live(old)=='hdr' else 0
        apply('srgb' if arg=='--sdr' or live(old)=='hdr' else 'hdr',old)
    elif arg in ('','--check','--undo'):install(arg)
    else:raise ValueError('Use --check, --undo, --sdr or no arguments.')
if __name__=='__main__':
    arg=sys.argv[1] if len(sys.argv)>1 else ''
    try:sys.exit(main(arg))
    except Exception as e:
        if arg in ('--toggle','--balance'):notify(str(e))
        else:print(str(e),file=sys.stderr)
        sys.exit(2)
