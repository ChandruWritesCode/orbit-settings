#!/usr/bin/python3
"""Orbit Phone shared Wi-Fi update. Run as desktop user. --check or --undo."""
from pathlib import Path
import os,sys,tempfile,json,hashlib,subprocess as sp,time,shutil

def qt_tool(name):
    # The copied device helper only needs the resolver during patch installation.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    try:
        from orbit_platform import qt_tool as resolve
        return resolve(name)
    finally:
        sys.path.pop(0)

home=Path.home()
base=home/'.config/quickshell'
dash=base/'caelestia/modules/dashboard'
widgets=base/'desktop-widget-control/ui'
state=home/'.local/state/orbit-campus'
files=[dash/'orbit_phone.py',widgets/'scripts/orbit_phone.py',dash/'PhonePage.qml',dash.parent/'drawers/ContentWindow.qml',home/'.local/bin/mirror-oneplus',home/'.local/bin/lock-oneplus',home/'.local/share/applications/oneplus-mirror.desktop',home/'.local/bin/disconnect-oneplus',base/'caelestia/components/ScreenState.qml',widgets/'widgets/OrbitPhone.qml']
backend=r'''
# Orbit Campus. Keep classic TCP restricted to the verified hotspot.
def network():
    active=subprocess.check_output(['nmcli','-t','-f','UUID,DEVICE','connection','show','--active'],text=True,timeout=4)
    for entry in active.splitlines():
        uuid,_,dev=entry.partition(':')
        if re.fullmatch('[a-fA-F0-9-]{36}',uuid) and re.fullmatch(r'[\w.-]+',dev) and (Path('/sys/class/net')/dev/'wireless').exists():
            return uuid,dev
    raise ValueError('Connect your computer to Wi-Fi first.')

def address(text,dev):
    try: a=ipaddress.IPv4Address(text.strip())
    except ValueError: raise ValueError('Enter the phone Wi-Fi IPv4 address.') from None
    if a.is_multicast or a.is_loopback or a.is_unspecified or a.is_reserved:
        raise ValueError('Use the OnePlus Wi-Fi address.')
    rows=json.loads(subprocess.check_output(['ip','-j','-4','route','get',str(a)],text=True,timeout=3))
    if not rows or rows[0].get('dev')!=dev or rows[0].get('type','unicast')!='unicast':
        raise ValueError('The phone address is not routed through your Wi-Fi.')
    return str(a)

def endpoint(ip,port):
    if not re.fullmatch('[0-9]{4,5}',port) or not 1024<=int(port)<=65535 or int(port)==5555:
        raise ValueError('Use the Wireless debugging port shown by Android, not 5555.')
    return ip+':'+str(int(port))

def gs_host():
    try:
        for p in snapshot()['phones']:
            if p['online'] and MODEL in p['name'].upper():
                return device_host(p['path']) or ''
    except Exception: pass
    return ''

def gs_connect(ip):
    subprocess.run(['gapplication','action',APP,'connect',"'lan://"+ip+":1716'"],timeout=4,check=True,capture_output=True)

def sdk_path():
    sdk=Path.home()/'Android/Sdk/platform-tools/adb'
    return str(sdk) if sdk.is_file() else shutil.which('adb')

def signed_service(s,prefs):
    m=re.fullmatch(r'adb-(.+)-[^.]+\._adb-tls-connect\._tcp\.?',s)
    return bool(m and prefs.get('device') and hashlib.sha256(m[1].encode()).hexdigest()==prefs['device'])

def open_tls(target,prefs,net):
    if network()!=net: raise ValueError('Wi-Fi changed. Retry.')
    if target not in authorized():
        run_adb('connect',target,deadline=6)
    if target not in authorized():
        raise ValueError('No link. Check the main debugging port or use USB if campus Wi-Fi isolates devices.')
    try:
        fp=check_device(target,prefs)
    except Exception:
        run_adb('disconnect',target)
        raise
    prefs.update(device=fp,campus=dict(profile=net[0],target=target))
    write_json(PREFS,prefs)
    return target

def pick(prefs,allow_usb=True):
    devices=authorized()
    for s in devices:
        if signed_service(s,prefs):
            check_device(s,prefs)
            return s,'Wireless debugging'
    if allow_usb:
        try: return wired(prefs)[0],'USB'
        except ValueError: pass
    net=network()
    if prefs.get('profile')==net[0]:
        return tcp_target('mirror',prefs),'Hotspot'
    saved=prefs.get('campus',{})
    same=saved.get('profile')==net[0]
    last=saved.get('target','') if same else ''
    host=gs_host()
    if last and last in devices:
        check_device(last,prefs)
        return last,'Wireless debugging'
    try: entries=run_adb('mdns','services',deadline=4).splitlines()
    except (ValueError,subprocess.TimeoutExpired):entries=[]
    for line in entries:
        f=line.split()
        if len(f)!=3 or f[1].rstrip('.')!='_adb-tls-connect._tcp':continue
        ip,_,port=f[2].rpartition(':')
        if not (host and ip==host or signed_service(f[0]+'.'+f[1],prefs)):continue
        try: target=endpoint(address(ip,net[1]),port)
        except ValueError: continue
        return open_tls(target,prefs,net),'Wireless debugging'
    if last:
        ip,_,port=last.partition(':')
        if not host or host==ip:
            return open_tls(endpoint(address(ip,net[1]),port),prefs,net),'Wireless debugging'
    raise ValueError('Phone → Wi-Fi setup. Pair once or enter the current debugging port. USB also works.')

def campus(data):
    net=network()
    ip=address(data.get('ip','') or gs_host(),net[1])
    op=data['op']
    if op=='gs':
        gs_connect(ip)
        report('GSConnect request sent. Check the Connected indicator.')
        return
    if op=='pair':
        target=endpoint(ip,data['port'])
        code=data['code']
        if not re.fullmatch('[0-9]{6}',code):raise ValueError('Enter the six-digit pairing code.')
        if network()!=net: raise ValueError('Wi-Fi changed. Retry.')
        report('Pairing with Android…',True)
        p=subprocess.run([sdk_path(),'pair',target],input=code+'\n',capture_output=True,text=True,timeout=20)
        if p.returncode or 'successfully paired' not in p.stdout.lower():
            raise ValueError('Pair failed. Check the pairing port and fresh code. Campus Wi-Fi may block peers.')
        report('Paired. Tap Mirror or enter the main Wireless debugging port and Connect.')
        return
    if op!='connect':raise ValueError('Unknown action')
    prefs=DEFAULTS|load_json(PREFS)
    target=open_tls(endpoint(ip,data['port']),prefs,net)
    launch(target,prefs,'Wireless debugging')

def launch(serial,prefs,route,extra=()):
    scr=shutil.which("scrcpy")
    if not scr: raise ValueError("scrcpy is missing.")
    flags=[[],["-m","1280","--max-fps=45"],["-m","960","--max-fps=30"]][prefs["quality"]][:]
    if not prefs["audio"]: flags.append("--no-audio")
    if prefs["dark"]: flags.append("--turn-screen-off")
    child=subprocess.Popen([scr,"--serial",serial,"--window-title=Orbit Phone",*flags,*extra],
        env=dict(os.environ,ADB=sdk_path()),stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
    try: result=child.wait(timeout=1.35)
    except subprocess.TimeoutExpired: result=None
    if result is not None:raise ValueError("scrcpy closed. Check phone authorization and retry.")
    report(route+' · Mirroring started.')
    if route=='Wireless debugging':
        try:
            if not gs_host():
                ip=serial.split(':')[0] if ':' in serial else ''
                if not ip:
                    wlan=run_adb('-s',serial,'shell','ip','-o','-4','addr','show','wlan0')
                    ip=re.search(r'inet\s+([0-9.]+)/',wlan)[1]
                gs_connect(address(ip,network()[1]))
        except Exception: pass

def mirror_task(mode,data=None,extra=()):
    SESSION.mkdir(parents=True,exist_ok=True,mode=0o700)
    with (SESSION/'control.lock').open('a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return
        prefs=DEFAULTS|load_json(PREFS)
        try:
            if mode in DEFAULTS:
                prefs[mode]=(prefs[mode]+1)%3 if mode=='quality' else not prefs[mode]
                write_json(PREFS,prefs)
                report('Options saved.')
                return
            report('Checking the OnePlus…',True)
            if mode=='campus': return campus(data)
            if mode=='disconnect':
                candidates=[]
                saved=prefs.get('campus',{}).get('target')
                for target in authorized():
                    if signed_service(target,prefs) or target==saved or target.endswith(':5555'):
                        try:check_device(target,prefs)
                        except ValueError:continue
                        candidates.append(target)
                if not candidates:raise ValueError('No active network connection for the OnePlus.')
                for target in candidates:run_adb('disconnect',target)
                report('Disconnected. Disable Wireless debugging on the phone to stop automatic reconnect.')
                return
            if mode=='usb':serial,route=wired(prefs)[0],'USB'
            elif mode=='setup':serial,route=tcp_target('setup',prefs),'Hotspot'
            elif mode=='tcpOff':
                try:serial=wired(prefs)[0]
                except ValueError:
                    if network()[0]!=prefs.get('profile'):
                        raise ValueError('Plug in USB to turn off legacy TCP. Wireless debugging is separate.')
                    serial=tcp_target(mode,prefs)
                run_adb('-s',serial,'usb')
                report('USB mode requested. Check Wireless debugging separately.')
                return
            elif mode in ('mirror','lock','disconnect'):
                serial,route=pick(prefs)
                if mode=='lock':
                    run_adb('-s',serial,'shell','input','keyevent','223')
                    report('Screen off requested.')
                    return
            else:raise ValueError('Unknown mirror action.')
            launch(serial,prefs,route,extra)
        except Exception as e:
            msg=str(e) if isinstance(e,ValueError) else 'No response. Check Wi-Fi and debugging, or use USB.'
            report(msg[:135])
            if shutil.which('notify-send'):subprocess.run(['notify-send','Orbit Phone',msg[:135]])
            raise SystemExit(1)
'''
ui=r'''
    property bool networkOpen: false
    Binding {
        target: page.screenState
        property: "orbitWifiInput"
        value: true
        when: page.networkOpen && page.visible && page.screenState.dashboard
    }
    onVisibleChanged: if (!visible) { networkOpen=false; pin.clear() }
    onNetworkOpenChanged: if (!networkOpen) pin.clear()
    Connections {
        target: page.screenState
        function onDashboardChanged() {
            if (!page.screenState.dashboard) { page.networkOpen=false; pin.clear() }
        }
    }
    component Entry: Rectangle {
        property alias value: field.text
        property string hint
        property bool secret: false
        function clear() { field.clear() }
        Layout.fillWidth: true
        Layout.preferredWidth: 1
        implicitHeight: 40
        color: Colours.palette.m3surfaceContainerHigh
        radius: 14
        border.color: field.activeFocus ? page.accent : Qt.alpha(page.muted,0.3)
        StyledText {
            visible: !field.text
            anchors.left: parent.left
            anchors.leftMargin: 11
            anchors.verticalCenter: parent.verticalCenter
            color: page.muted
            font.pixelSize: 13
            text: parent.hint
        }
        TextInput {
            id: field
            anchors.fill: parent
            anchors.margins: 10
            clip: true
            verticalAlignment: TextInput.AlignVCenter
            font.pixelSize: 14
            color: Colours.palette.m3onSurface
            echoMode: parent.secret ? TextInput.Password : TextInput.Normal
            maximumLength: parent.secret ? 6 : 15
            inputMethodHints: Qt.ImhNoPredictiveText | Qt.ImhSensitiveData
        }
    }
    Process {
        id: wifiJob
        stdinEnabled: true
        command: ["/usr/bin/python3",page.link.script,"campus"]
        property string operation: ""
        onStarted: {
            write(JSON.stringify({op:operation,ip:host.value.trim(),port:port.value.trim(),code:operation==="pair"?pin.value:""})+"\n")
            pin.clear()
            if (operation==="pair") port.clear()
        }
    }
    function wifiDo(op) {
        if (wifiJob.running) return
        wifiJob.operation=op
        wifiJob.running=true
    }
'''
panel=r'''
                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 16
                    spacing: 7
                    visible: page.networkOpen
                    RowLayout {
                        Title { text: "Shared Wi-Fi" }
                        PhoneButton { glyph:"arrow_back"; label:"Back"; implicitHeight:32; onTapped:page.networkOpen=false }
                    }
                    Small { text:"1   On the OnePlus, enable Wireless debugging → Pair with pairing code."; wrapMode:Text.WordWrap; maximumLineCount:2 }
                    Small { text:"Enter the phone IP, pairing port and code. Skip Pair if already paired."; wrapMode:Text.WordWrap; maximumLineCount:2 }
                    RowLayout {
                        Entry { id:host; hint:"Phone IPv4"; Layout.preferredWidth: 160 }
                        Entry { id:port; hint:"Port"; Layout.preferredWidth: 80 }
                        Entry { id:pin; hint:"6-digit code"; secret:true; Layout.preferredWidth: 110 }
                    }
                    Small { text:"2   Replace the port with the one on the main Wireless debugging screen."; wrapMode:Text.WordWrap; maximumLineCount:2 }
                    RowLayout {
                        enabled: !wifiJob.running && !page.link.mirrorState.busy
                        PhoneButton { label:"Pair"; glyph:"key"; enabled:pin.value.length===6 && !!port.value; Layout.fillWidth:true; onTapped:page.wifiDo("pair") }
                        PhoneButton { label:"Connect"; glyph:"screen_share"; prominent:true; enabled:!!port.value && !pin.value; Layout.fillWidth:true; onTapped:page.wifiDo("connect") }
                        PhoneButton { label:"GSConnect"; glyph:"sync"; Layout.fillWidth:true; onTapped:page.wifiDo("gs") }
                    }
                    Small { text:"GSConnect uses only the IP. If peer traffic is blocked, try USB mirroring."; wrapMode:Text.WordWrap; maximumLineCount:2 }
                }
'''
def swap(text,old,new):
    if text.count(old)!=1:raise ValueError('Unsupported version near '+old[:44])
    return text.replace(old,new)
def build(i,s):
    if i in (0,1):
        s=s[:s.index('def mirror_task(mode):')]+backend+s[s.index('\ndef action(key,path='):]
        s=swap(s,'if argv==["watch"]: watch()', '''if argv==["campus"]: mirror_task("campus",json.loads(sys.stdin.readline(512)))
        elif argv and argv[0] in ("mirror","lock","disconnect"): mirror_task(argv[0],extra=argv[1:])
        elif argv==["watch"]: watch()''')
        s=s.replace('ADB lost the phone. Check USB approval and the hotspot.','ADB lost the phone. Check debugging approval and the connection.')
        s=s.replace('This is a different phone. Check your hotspot.','This is a different phone. Verify the device address.')
        return s
    if i==2:
        s=swap(s,'import QtQuick\n','import QtQuick\nimport Quickshell.Io\n')
        s=swap(s,'    property string hint: ""',ui+'\n    property string hint: ""')
        s=swap(s,' : "OnePlus hotspot" }',' : "Screen mirror" }\n                        PhoneButton { label:page.networkOpen?"Actions":"Wi-Fi setup"; implicitHeight:34; onTapped:page.networkOpen=!page.networkOpen }')
        s=swap(s,'Join your phone hotspot. Use USB setup after a reboot.','Mirror detects paired Wi-Fi, USB or your hotspot. Hotspot setup is for private use only.')
        s=swap(s,'? "Enable TCP":"USB setup"', '? "Enable TCP":"Hotspot"')
        s=swap(s,'Layout.preferredHeight: 330\n                ColumnLayout {','Layout.preferredHeight: 330\n'+panel+'\n                ColumnLayout {\n                    visible: !page.networkOpen')
        return s
    if i==3:
        return swap(s,'WlrLayershell.keyboardFocus: screenState.launcher || screenState.session ?', 'WlrLayershell.keyboardFocus: screenState.launcher || screenState.session || (screenState.dashboard && screenState.orbitWifiInput) ?')
    if i==9:
        return swap(s,'Str.t("phone.setup")','"Hotspot"')
    if i==8:
        return swap(s,'    property bool dashboard\n','    property bool dashboard\n    property bool orbitWifiInput: false\n')
    if i in (4,5,7):
        if 'gateway' not in s:raise ValueError('Unrecognized OnePlus shortcut')
        import shlex
        return '#!/bin/sh\nexec /usr/bin/python3 '+shlex.quote(str(files[0]))+(' mirror "$@"' if i==4 else ' lock' if i==5 else ' disconnect')+'\n'
    return swap(s,'Connect to the OnePlus hotspot and mirror with scrcpy','Mirror the verified OnePlus over Wi-Fi, USB or hotspot')
def digest(data):return hashlib.sha256(data).hexdigest()
def put(p,data,mode):
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:
        f.write(data)
        os.fchmod(f.fileno(),mode)
    os.replace(f.name,p)
def restart():
    def run(*cmd):
        return sp.run(cmd,timeout=28,text=True,capture_output=True,check=True).stdout
    def wait(name):
        for _ in range(24):
            try:
                out=run('qs','ipc','-c',name,'show')
                if out.strip() and ('nexus' if name=='caelestia' else 'desktopWidgets') in out:return
            except sp.CalledProcessError:pass
            time.sleep(.45)
        raise RuntimeError(name+' did not load')
    run('caelestia','shell','-rd')
    wait('caelestia')
    sp.run(['qs','kill','-c','desktop-widget-control'],capture_output=True,timeout=8)
    time.sleep(.65)
    run('qs','-n','-d','-c','desktop-widget-control')
    wait('desktop-widget-control')
def install(arg):
    if os.getuid()==0 or arg not in ('','--check','--undo'):raise ValueError('Run without sudo. Optional flags are --check or --undo.')
    if any(p.is_symlink() or not p.is_file() for p in files):raise ValueError('Missing or linked Phone files. Nothing changed.')
    before=[p.read_bytes() for p in files]
    modes=[p.stat().st_mode&0o777 for p in files]
    manifest=state/'installed.json'
    if manifest.exists():
        info=json.loads(manifest.read_text())
        if list(map(digest,before))!=info['after']:raise ValueError('Phone files changed since install. Backup kept in '+str(state))
        originals=[(state/str(i)).read_bytes() for i in range(len(files))]
        if list(map(digest,originals))!=info['before']:raise ValueError('Backup mismatch')
    else:
        if arg=='--undo':raise ValueError('No active campus update.')
        originals=before
    out=originals if arg=='--undo' else [build(i,b.decode()).encode() for i,b in enumerate(originals)]
    with tempfile.TemporaryDirectory() as td:
        for p,b in zip(files,out):
            tmp=Path(td)/p.name
            tmp.write_bytes(b)
            if p.suffix=='.py':compile(b,str(p),'exec')
            elif p.suffix=='.qml':sp.run([qt_tool("qmlcachegen"),'-o',str(tmp)+'c',str(tmp)],check=True)
            elif p.parent.name=='bin':sp.run(['bash','-n',str(tmp)],check=True)
    if arg=='--check' or before==out:print('Orbit Phone checks passed.');return
    state.mkdir(mode=0o700,parents=True,exist_ok=True)
    if not manifest.exists():
        for i,b in enumerate(before):put(state/str(i),b,0o600)
    done=[]
    try:
        for i,p in enumerate(files):
            if p.read_bytes()!=before[i]:raise ValueError('Concurrent edit, stopping.')
            put(p,out[i],modes[i]);done.append(i)
        restart()
        if arg=='--undo':manifest.unlink()
        else:put(manifest,json.dumps(dict(before=list(map(digest,originals)),after=list(map(digest,out)))).encode(),0o600)
    except BaseException:
        for i in reversed(done):put(files[i],before[i],modes[i])
        if done:
            print('Reverted the update. Restarting previous shell.')
            restart()
        raise
    print('Original phone controls restored.' if arg=='--undo' else 'Installed. Open Dashboard → Phone → Wi-Fi setup.')
if __name__=='__main__':
    try:install(sys.argv[1] if len(sys.argv)>1 else '')
    except Exception as e:sys.exit('Orbit Phone stopped. '+str(e))
