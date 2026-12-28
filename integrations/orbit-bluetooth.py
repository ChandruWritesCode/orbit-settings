#!/usr/bin/python3
"""Local Caelestia Bluetooth repair. Install without sudo, or use --check / --undo."""
import html,os,sys,time,tempfile,subprocess as sp,json,re,shutil,hashlib,fcntl
from pathlib import Path

def qt_tool(name):
    # The copied device helper only needs the resolver during patch installation.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    try:
        from orbit_platform import qt_tool as resolve
        return resolve(name)
    finally:
        sys.path.pop(0)

from gi.repository import Gio,GLib
HOME=Path.home()
SHELL=HOME/'.config/quickshell/caelestia'
BASE=HOME/'.local/state/orbit-bluetooth'
HELPER=BASE/'action.py'
A='org.bluez.Adapter1'
D='org.bluez.Device1'
P='org.freedesktop.DBus.Properties'
V=GLib.Variant
def require(cond,msg):
    if not cond: raise RuntimeError(msg)
def notify(msg):
    print(msg,flush=True)
    sp.run(['notify-send','-a','Caelestia','Bluetooth',html.escape(str(msg))],timeout=6)
def call(path,iface,method,args=None,ms=7000):
    return bus.call_sync('org.bluez',path,iface,method,args,None,Gio.DBusCallFlags.NONE,ms,None).unpack()
def props(path,iface=D):
    return call(path,P,'GetAll',V('(s)',(iface,)))[0]
def change(path,iface,key,value):
    call(path,P,'Set',V('(ssv)',(iface,key,V('b' if isinstance(value,bool) else 's',value))))
    require(props(path,iface).get(key)==value,key+' change was not accepted.')
def dialog(kind,text,*opts):
    return sp.run(['zenity','--'+kind,'--title=Bluetooth',*([] if kind=='entry' else ['--no-markup']),'--text='+text,'--timeout=45',*opts],capture_output=True,text=True,timeout=50)
def power(path,on):
    if on:
        radios=[d for d in Path('/sys/class/rfkill').glob('rfkill*') if (d/'type').read_text().strip()=='bluetooth']
        require(not any(int((d/'hard').read_text()) for d in radios),'Hardware radio block is active. Check airplane mode.')
        if any(int((d/'soft').read_text()) for d in radios):
            cmd=['/usr/bin/rfkill','unblock','bluetooth']
            if sp.run(cmd,timeout=4).returncode:
                require(sp.run(['/usr/bin/pkexec',*cmd],timeout=60).returncode==0,'Bluetooth is still software blocked.')
    for i in range(12):
        try:
            if props(path,A)['Powered']!=on:change(path,A,'Powered',on)
            return
        except (GLib.Error,RuntimeError) as e:
            if i==11 or not on or 'AccessDenied' in str(e):raise
            time.sleep(.25)
def connect(path,on):
    info=props(path)
    if on:
        require(not info.get('Blocked'),'Unblock this device in Connected devices first.')
        require(props(path.rsplit('/',1)[0],A)['Powered'],'Turn Bluetooth on before connecting.')
    if info['Connected']!=on:call(path,D,'Connect' if on else 'Disconnect',ms=30000)
    time.sleep(.5)
    require(props(path)['Connected']==on,'Connection state did not settle. Check range and other active connections.')
METHODS={'Release':'','Cancel':'','RequestPinCode':'o>s','DisplayPinCode':'os','RequestPasskey':'o>u','DisplayPasskey':'ouq','RequestConfirmation':'ou','RequestAuthorization':'o','AuthorizeService':'os'}
def agent_info():
    xml='<node><interface name="org.bluez.Agent1">'
    for method,spec in METHODS.items():
        inp,_,out=spec.partition('>')
        xml+='<method name="'+method+'">'+''.join(f'<arg type="{t}" direction="{direction}"/>' for direction,types in [('in',inp),('out',out)] for t in types)+'</method>'
    return Gio.DBusNodeInfo.new_for_xml(xml+'</interface></node>')
def pair(path):
    info=props(path)
    require(not info.get('Blocked'),'Device is blocked.')
    if info.get('Bonded'):return connect(path,True)
    require(not info.get('Paired'),'Temporary pairing still active. Disconnect the device and retry once it clears.')
    label=info['Address']
    owner=bus.call_sync('org.freedesktop.DBus','/org/freedesktop/DBus','org.freedesktop.DBus','GetNameOwner',V('(s)',('org.bluez',)),None,Gio.DBusCallFlags.NONE,3000,None).unpack()[0]
    agent='/org/caelestia/OrbitPair'
    manager='org.bluez.AgentManager1'
    loop=GLib.MainLoop()
    errors=[]
    displays=[]
    def dismiss():
        while displays:
            p=displays.pop()
            if p.poll() is None:p.terminate()
    def handle(conn,sender,obj,iface,method,args,reply):
        vals=args.unpack()
        try:
            require(sender==owner and (not vals or vals[0]==path),'Unexpected request')
            result=None
            if method in ('Release','Cancel'):dismiss()
            elif method in ('DisplayPinCode','DisplayPasskey'):
                code=str(vals[1]) if method=='DisplayPinCode' else f'{vals[1]:06d}'
                dismiss()
                displays.append(sp.Popen(['zenity','--info','--no-markup','--timeout=60','--title=Bluetooth','--text=Enter '+code+' on '+label]))
            elif method in ('RequestPinCode','RequestPasskey'):
                r=dialog('entry','Enter the Bluetooth PIN for '+label)
                pin=r.stdout.rstrip('\n')
                require(r.returncode==0 and 0<len(pin)<=16,'Cancelled')
                if method=='RequestPasskey':
                    require(re.fullmatch('[0-9]{1,6}',pin),'Invalid passkey')
                    result=V('(u)',(int(pin),))
                else:result=V('(s)',(pin,))
            else:
                question={'RequestAuthorization':'Allow pairing?','AuthorizeService':'Allow Bluetooth service '+str(vals[-1])+'?'}.get(method)
                if method=='RequestConfirmation':question=f'Does the other device show {vals[1]:06d}?'
                require(question and dialog('question',label+'\n'+question,'--default-cancel').returncode==0,'Declined')
            reply.return_value(result)
        except Exception:reply.return_dbus_error('org.bluez.Error.Rejected','Request declined')
    def finished(conn,res,*_):
        try:conn.call_finish(res)
        except GLib.Error as e:errors.append(e)
        loop.quit()
    node=agent_info()
    registration=bus.register_object(agent,node.interfaces[0],handle,None,None)
    try:
        call('/org/bluez',manager,'RegisterAgent',V('(os)',(agent,'KeyboardDisplay')))
        bus.call('org.bluez',path,D,'Pair',None,None,Gio.DBusCallFlags.NONE,80000,None,finished,None)
        loop.run()
        if errors:
            try:call(path,D,'CancelPairing')
            except GLib.Error:pass
            raise errors[0]
        stable=0
        for _ in range(20):
            state=props(path)
            stable=stable+1 if state.get('Bonded') and state.get('Paired') else 0
            if stable>=5:break
            time.sleep(.25)
        require(stable>=5,'No saved bond. Put the accessory in pairing mode. If it remembers an old pairing, clear that entry on the accessory and retry.')
    finally:
        dismiss()
        try:call('/org/bluez',manager,'UnregisterAgent',V('(o)',(agent,)))
        except GLib.Error:pass
        bus.unregister_object(registration)
    try:connect(path,True)
    except Exception as e:notify('Bond saved. Could not connect automatically. '+str(e));return
    notify('Pairing saved and device connected.')
def audio(path):
    addr=props(path)['Address'].replace(':','_').upper()
    cards=json.loads(sp.check_output(['pactl','--format=json','list','cards'],timeout=5))
    card=next((c for c in cards if c['name'].upper()=='BLUEZ_CARD.'+addr),None)
    if not card:
        notify('No active Bluetooth audio card for this device. Connect an audio device first.')
        return
    profiles=card.get('profiles',{})
    choices=[]
    for key,item in profiles.items():
        if key=='off' or item.get('available') in ('no',False):continue
        choices.extend([key,item.get('description',key),'Current' if key==card.get('active_profile') else ''])
    require(choices,'No audio profiles available.')
    r=sp.run(['zenity','--list','--title=Bluetooth audio','--width=700','--height=410','--column=Profile','--column=Description','--column=State','--print-column=1',*choices],capture_output=True,text=True)
    if r.returncode==0:
        selected=r.stdout.strip()
        require(selected in choices[::3],'Select an available profile.')
        sp.run(['pactl','set-card-profile',card['name'],selected],timeout=8,check=True)
        notify('Audio profile selected. '+selected)
def reconnect(adapter):
    for pref in BASE.glob('reconnect-dev_*'):
        path=adapter+'/'+pref.name.removeprefix('reconnect-')
        try:
            info=props(path)
            if info.get('Bonded') and info.get('Trusted') and not info.get('Blocked') and not info.get('Connected'):
                connect(path,True)
        except Exception as e:
            notify('Reconnect failed. '+str(e))
def action(op,path,value=''):
    global bus
    require(re.fullmatch('/org/bluez/hci[0-9]+(/dev_[0-9A-F_]{17})?',path),'Bluetooth adapter or device unavailable.')
    bus=Gio.bus_get_sync(Gio.BusType.SYSTEM,None)
    lock=(BASE/('pair.lock' if op=='pair' else path.split('/')[-1]+'.lock')).open('a')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:raise RuntimeError('Bluetooth operation already in progress.')
    if op=='power':
        power(path,value=='true')
        if value=='true' and any(BASE.glob('reconnect-dev_*')):
            lock.close()
            time.sleep(1)
            reconnect(path)
    elif op=='audio':audio(path)
    elif op=='reconnect':
        pref=BASE/('reconnect-'+path.split('/')[-1])
        info=props(path)
        if pref.exists():
            pref.unlink()
            notify('Reconnect on Bluetooth power-on disabled for this device.')
        else:
            require(info.get('Bonded') and info.get('Trusted') and not info.get('Blocked'),'Enable Trusted on a saved, unblocked device first.')
            if dialog('question','Reconnect '+info['Address']+' when you enable Bluetooth in Caelestia?','--default-cancel').returncode==0:
                write(pref,b'1')
                notify('Reconnect enabled. Select this option again to disable it.')
    elif op=='pair':pair(path)
    elif op=='connect':connect(path,value=='true')
    elif op=='forget':
        if dialog('question','Remove the saved pairing for '+props(path)['Address']+'?','--default-cancel').returncode==0:
            call(path.rsplit('/',1)[0],A,'RemoveDevice',V('(o)',(path,)))
            (BASE/('reconnect-'+path.split('/')[-1])).unlink(missing_ok=True)
    elif op=='rename':
        r=dialog('entry','Local Bluetooth name','--entry-text='+props(path)['Alias'])
        if r.returncode==0:
            name=r.stdout.strip()
            require(name and len(name.encode())<=248,'Choose a shorter non-empty name.')
            change(path,D,'Alias',name)
    elif op in ('Trusted','Blocked','WakeAllowed','Pairable','Discoverable'):
        iface=A if op in ('Pairable','Discoverable') else D
        require(op in props(path,iface),op+' is unavailable for this device.')
        change(path,iface,op,value=='true')
    else:raise ValueError('Unsupported operation')

FILES=['utilities/cards/Toggles','bar/popouts/Bluetooth','nexus/pages/BluetoothPage','nexus/pages/bluetooth/BluetoothPairing','nexus/pages/bluetooth/BtDeviceInfo']
def patch(index,s):
    def sub(old,new):
        nonlocal s
        require(s.count(old)==1,'Unexpected version in '+FILES[index]+' near '+old[:35])
        s=s.replace(old,new)
    if 'import Quickshell\n' not in s:sub('import QtQuick\n','import QtQuick\nimport Quickshell\n')
    args='["/usr/bin/python3", '+json.dumps(str(HELPER))+', "--action", '
    if index!=3:
        sub('    id: root\n','''    id: root

    function orbitBt(action, target, value = false): void {
        Quickshell.execDetached('''+args+'''action, target?.dbusPath ?? "", String(value)]);
    }
''')
    if index==0:
        sub('if (adapter)\n                                adapter.enabled = !adapter.enabled;', 'root.orbitBt("power", adapter, !adapter?.enabled);')
    if index==1:
        sub('if (adapter)\n                adapter.enabled = checked;', 'root.orbitBt("power", adapter, checked);')
        sub('if (adapter)\n                adapter.discovering = checked;', '''if (adapter?.enabled) {
                adapter.discovering = checked;
                if (checked) scanLimit.restart();
                else scanLimit.stop();
            }''')
        sub('    width: 300','''    readonly property Timer orbitScanTimer: Timer {
        id: scanLimit
        interval: 60000
        onTriggered: {
            const a = Bluetooth.defaultAdapter;
            if (a?.discovering) a.discovering = false;
        }
    }
    Component.onDestruction: {
        const a = Bluetooth.defaultAdapter;
        if (scanLimit.running && a?.discovering) a.discovering = false;
    }
    width: 300''')
        sub('label: Tr.trCtx("Discovering", "bluetooth adapter state")','''label: "Scan nearby · 60 s"
        enabled: Bluetooth.defaultAdapter?.enabled ?? false''')
        sub('disabled: device.loading','disabled: device.loading || !(device.modelData?.adapter?.enabled ?? false)')
        sub('onClicked: device.modelData.connected = !device.modelData.connected','''onClicked: {
                        const d = device.modelData;
                        if (d?.connected || d?.bonded) root.orbitBt("connect", d, !d.connected);
                        else if (d) root.orbitBt("pair", d);
                    }''')
        sub('onClicked: device.modelData.forget()', 'onClicked: root.orbitBt("forget", device.modelData)')
    if index==2:
        for key,op in [('enabled','power'),('discoverable','Discoverable'),('pairable','Pairable')]:
            sub('if (root.adapter)\n                    root.adapter.'+key+' = checked;',f'root.orbitBt("{op}", root.adapter, checked);')
        sub('device.modelData.connected = !device.connected;', 'root.orbitBt("connect", device.modelData, !device.connected);')
    if index==3:
        sub('import Quickshell.Bluetooth','import Quickshell.Io\nimport Quickshell.Bluetooth')
        start=s.index('    function setScan')
        end=s.index('    title:',start)
        s=s[:start]+'''    property string pairingPath: ""
    property bool ownsScan: false
    function setScan(on: bool): void {
        if (on && adapter?.enabled && !pairJob.running && !ownsScan) {
            if (!adapter.discovering) {
                ownsScan = true;
                adapter.discovering = true;
                scanLimit.restart();
            }
        } else if (!on && ownsScan) {
            scanLimit.stop();
            ownsScan = false;
            if (adapter?.enabled) adapter.discovering = false;
        }
    }
    readonly property Timer orbitScanTimer: Timer {
        id: scanLimit
        interval: 60000
        onTriggered: {
            root.setScan(false);
        }
    }
    readonly property Process orbitPairProcess: Process {
        id: pairJob
        onExited: code => {
            root.pairingPath = "";
            if (code === 0 && root.visible) root.nState.closeSubPage();
            else if (root.visible) root.setScan(true);
        }
    }
    function startPair(path: string): void {
        if (pairJob.running || !path) return;
        setScan(false);
        pairingPath = path;
        pairJob.command = '''+args+'''"pair", path];
        pairJob.running = true;
    }

'''+s[end:]
        sub('Component.onCompleted: setScan(true)','Component.onCompleted: setScan(visible)')
        sub('text: Tr.tr("Available devices")','''text: pairJob.running ? "Waiting for a saved pairing…" : root.adapter?.discovering ? "Scanning · tap to stop" : "Tap to scan again"''')
        sub('            StyledText {\n                id: headerText','''            StateLayer {
                disabled: pairJob.running
                onClicked: {
                    if (root.ownsScan) root.setScan(false);
                    else if (root.adapter?.discovering) root.adapter.discovering = false;
                    else root.setScan(true);
                }
            }
            StyledText {
                id: headerText''')
        sub('placeholderText: Tr.tr("Searching for devices…")','placeholderText: pairJob.running ? "Pairing…" : root.adapter?.discovering ? "Searching for devices…" : "Scan paused"')
        sub('indeterminate: true','indeterminate: root.adapter?.discovering ?? false')
        sub('property bool wasPairing','readonly property bool busy: (modelData?.pairing ?? false) || (root.pairingPath !== "" && root.pairingPath === modelData?.dbusPath)')
        sub('property real textOpacity: modelData?.pairing ?', 'property real textOpacity: busy ?')
        start=s.index('                Connections {\n                    function onPairedChanged')
        end=s.index('                StateLayer {',start)
        s=s[:start]+s[end:]
        sub('disabled: newDevice.modelData?.pairing ?? false','disabled: pairJob.running || (newDevice.modelData?.pairing ?? false)')
        sub('newDevice.modelData?.pair();\n                        newDevice.wasPairing = true;', 'if (newDevice.modelData) root.startPair(newDevice.modelData.dbusPath);')
        s=s.replace('newDevice.modelData?.pairing ?', 'newDevice.busy ?').replace('newDevice.busy ?? false','newDevice.modelData?.pairing ?? false')
    if index==4:
        sub('root.device?.forget();\n                    root.nState.closeSubPage();','root.orbitBt("forget", root.device);')
        sub('root.device.connected = !root.connected','root.orbitBt("connect", root.device, !root.connected)')
        for k in ('trusted','blocked','wakeAllowed'):
            sub('root.device.'+k+' = checked;', 'root.orbitBt("'+k[0].upper()+k[1:]+'", root.device, checked);')
        sub('        // Connection group','''        RowButton {
            icon: "edit"
            text: "Rename device"
            onClicked: root.orbitBt("rename", root.device)
        }
        RowButton {
            icon: "headphones"
            text: "Audio profiles and codecs"
            subtext: "Choose an available profile for this connected device"
            disabled: !root.connected
            onClicked: root.orbitBt("audio", root.device)
        }
        RowButton {
            icon: "sync"
            text: "Toggle reconnect on power-on"
            subtext: "For trusted devices when Bluetooth is switched on in Caelestia"
            onClicked: root.orbitBt("reconnect", root.device)
        }
        // Connection group''')
    return s.encode()

def write(p,data):
    if data is None:
        p.unlink(missing_ok=True)
        return
    p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:
        f.write(data)
    os.replace(f.name,p)
def digest(b):return hashlib.sha256(b).hexdigest() if b is not None else None
def install(mode):
    require(os.getuid()!=0,'Run without sudo.')
    targets=[SHELL/'modules'/(x+'.qml') for x in FILES]+[HELPER]
    require(not any(f.is_symlink() for f in targets),'Linked files found. Refusing to replace them.')
    before=[p.read_bytes() if p.exists() else None for p in targets]
    manifest=BASE/'installed.json'
    if manifest.exists():
        meta=json.loads(manifest.read_text())
        require([digest(x) for x in before]==meta['after'],'Shell files changed. Backups kept at '+str(BASE))
        updated=[(BASE/str(i)).read_bytes() if h else None for i,h in enumerate(meta['before'])]
        require([digest(x) for x in updated]==meta['before'],'Backup mismatch')
    else:
        require(mode!='--undo','No active Bluetooth patch.')
        updated=before
    if mode!='--undo':
        originals=updated
        require(all(originals[:-1]),'Local Caelestia QML files missing.')
        for tool in ['zenity','notify-send','rfkill','pactl']:
            require(shutil.which(tool),'Missing '+tool)
        updated=[patch(i,b.decode()) for i,b in enumerate(originals[:-1])]+[Path(__file__).read_bytes()]
        with tempfile.TemporaryDirectory() as directory:
            for path,data in zip(targets[:-1],updated):
                temp=Path(directory)/path.name
                temp.write_bytes(data)
                sp.run([qt_tool("qmlcachegen"),'-o',str(temp)+'c',str(temp)],check=True)
        print('Five Bluetooth components compiled.')
        if mode=='--check':return
        if updated==before:
            print('Bluetooth repair is up to date.');return
        if not manifest.exists():
            for i,b in enumerate(originals):
                if b is not None:write(BASE/str(i),b)
        meta=dict(before=list(map(digest,originals)),after=list(map(digest,updated)))
    order=list(range(len(targets)))
    if mode!='--undo':order.reverse()
    done=[]
    try:
        for i in order:
            if updated[i]!=before[i]:
                write(targets[i],updated[i]);done.append(i)
        if mode=='--undo':manifest.unlink()
        else:write(manifest,json.dumps(meta).encode())
    except BaseException:
        for i in reversed(done):write(targets[i],before[i])
        raise
    print('Bluetooth patch restored.' if mode=='--undo' else 'Bluetooth patch installed. Backup in '+str(BASE))
if __name__=='__main__':
    try:
        if sys.argv[1:2]==['--action']:action(*sys.argv[2:])
        else:
            require(sys.argv[1:] in ([],['--undo'],['--check']),'Use --check, --undo or no flags.')
            install(sys.argv[1] if len(sys.argv)>1 else '')
    except Exception as e:
        if sys.argv[1:2]==['--action']:notify('Bluetooth action failed. '+str(e))
        else:print(e,file=sys.stderr)
        sys.exit(1)
