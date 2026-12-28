#!/usr/bin/python3
"""Orbit Phone • local Caelestia and Desktop Widget Control integration for GSConnect."""
import json, os, re, shutil, subprocess, sys, time
from pathlib import Path
from gi.repository import Gio, GLib

APP = "org.gnome.Shell.Extensions.GSConnect"
ROOT = "/" + APP.replace(".", "/")
DB = "org.freedesktop.DBus"
PROPS = DB + ".Properties"
MP = "org.mpris.MediaPlayer2"
PLAYER = MP + ".Player"
MPATH = "/org/mpris/MediaPlayer2"
PREFIX = MP + ".GSConnect."
ACTIONS = {"sms", "share", "shareFile", "keyboard", "ping", "ring", "mount", "unmount", "muteCall",
           "clipboardPush", "clipboardPull", "shareText", "shareUri"}
bus = None

def connect_session():
    global bus
    if bus is not None and not bus.is_closed(): return bus
    # Quickshell can inherit a stale DBUS_SESSION_BUS_ADDRESS across shell restarts.
    address=Path("/run/user")/str(os.getuid())/"bus"
    flags=Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION
    try:
        if not address.is_socket(): raise FileNotFoundError
        bus=Gio.DBusConnection.new_for_address_sync("unix:path="+str(address),flags,None,None)
    except (GLib.Error,OSError):
        bus=Gio.bus_get_sync(Gio.BusType.SESSION,None)
    bus.set_exit_on_close(False)
    return bus

def call(dest, path, iface, method, sig=None, args=()):
    params = GLib.Variant(sig, args) if sig else None
    return connect_session().call_sync(dest, path, iface, method, params, None,
                         Gio.DBusCallFlags.NO_AUTO_START, 2200, None).unpack()


def activate(path, key, value=None):
    args = [] if value is None else [GLib.Variant("(sb)" if key=="shareFile" else "s", value)]
    call(APP, path, "org.gtk.Actions", "Activate", "(sava{sv})", (key, args, {}))

def names():
    return call(DB, "/org/freedesktop/DBus", DB, "ListNames")[0]

def player_data(name):
    p = call(name, MPATH, PROPS, "GetAll", "(s)", (PLAYER,))[0]
    meta = p.get("Metadata", {})
    playing = p.get("PlaybackStatus") == "Playing"
    return dict(bus=name, title=str(meta.get("xesam:title") or "")[:140],
                artist=", ".join(meta.get("xesam:artist", []))[:120],
                volume=round(max(0, min(p.get("Volume", 0), 1))*100), playing=playing,
                controls=[key for key, prop in (("Previous","CanGoPrevious"),("Next","CanGoNext"),
                    ("PlayPause","CanPause" if playing else "CanPlay")) if p.get(prop,True)]
                + (["quieter","louder"] if "Volume" in p else []))

# The SFTP action is enabled even while unmounted. Only a current GMount
# belonging to the selected paired LAN device is evidence of mounted storage.
def device_host(path):
    try:
        for ident in Gio.Settings.new(APP).get_strv("devices"):
            if ROOT+"/Device/"+re.sub(r"\W+","_",ident)!=path: continue
            cfg=Gio.Settings.new_with_path(APP+".Device","/org/gnome/shell/extensions/gsconnect/device/"+ident+"/")
            if cfg.get_boolean("paired"):
                return urlparse(cfg.get_string("last-connection")).hostname
    except (GLib.Error,ValueError):
        pass
    return None

def mounted_root(path):
    host=device_host(path)
    if not host: return None
    for mount in Gio.VolumeMonitor.get().get_mounts():
        root=mount.get_root()
        try:
            uri=urlparse(root.get_uri())
            if uri.scheme=="sftp" and uri.hostname==host and 1739<=(uri.port or 0)<=1764:
                return root
        except ValueError:
            continue
    return None

def action_file(path):
    return SESSION/("actions-"+hashlib.sha256(path.encode()).hexdigest()[:24]+".json")

def result(path,message,busy="",error=False):
    # No clipboard contents, paths, contact names or caller details in status.
    write_json(action_file(path),dict(message=message,busy=busy,error=error,stamp=time.time()))

def action_status(path):
    state=load_json(action_file(path))
    return state if time.time()-state.get("stamp",0)<(22 if state.get("busy") else 12) else {}

def storage(phone,key):
    path=phone["path"]
    if not device_host(path):
        raise ValueError("Reconnect the phone over Wi-Fi in GSConnect to use storage.")
    root=mounted_root(path)
    want=key!="unmount"
    if bool(root)!=want:
        op="mount" if want else "unmount"
        if op not in phone["actions"]:
            raise ValueError("Enable filesystem access in KDE Connect and select a shared folder.")
        result(path,"Mounting phone storage…" if want else "Unmounting phone storage…",key)
        activate(path,op)
        ctx=GLib.MainContext.default()
        for _ in range(60):
            while ctx.pending(): ctx.iteration(False)
            root=mounted_root(path)
            if bool(root)==want: break
            time.sleep(.2)
        else:
            raise ValueError("Allow storage in KDE Connect and choose a shared folder." if want else
                             "Storage is still mounted. Close open phone files and retry.")
    if key=="browse":
        # Use the actual GVfs URI. The by-name symlink can outlive the mount.
        uri=root.get_uri()
        opener=["nautilus","--new-window",uri] if shutil.which("nautilus") else ["gio","open",uri]
        if subprocess.run(opener,timeout=12,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode:
            raise ValueError("Storage mounted. Open the phone under Network in Files.")
        return "Opened phone storage in Files."
    return "Storage mounted. Select Browse to open it." if want else "Storage unmounted."

def local_clip():
    # Compare text only on explicit clipboard actions. Never pass it on argv.
    proc=subprocess.run(["wl-paste","--no-newline","--type","text"],capture_output=True,timeout=2)
    return proc.stdout if not proc.returncode else b""

def clipboard(phone,key):
    path=phone["path"]
    initial=local_clip()
    if key=="clipboardPush":
        if not initial:
            raise ValueError("Copy plain text first. Use Send files for attachments.")
        types=subprocess.run(["wl-paste","--list-types"],capture_output=True,timeout=2).stdout.splitlines()
        if b"text/uri-list" in types:
            raise ValueError("Use Send files for copied files, or copy plain text first.")
        if len(initial)>512*1024:
            raise ValueError("Share large text as a file.")
        # Check the GSConnect portal sees the same selection, not stale X11 data.
        if APP+".Clipboard" in names():
            seen=call(APP+".Clipboard",ROOT+"/Clipboard",APP+".Clipboard","GetText")[0]
            if seen.encode()!=initial:
                raise ValueError("GSConnect sees different text. Copy again or use Text or link.")
            # v73 subscribes to this signal even outside GNOME. Ask its
            # Wayland backend to read the current selection before pushing.
            connect_session().emit_signal(APP,ROOT+"/Clipboard",APP+".Clipboard","OwnerChange",None)
        elif os.environ.get("WAYLAND_DISPLAY"):
            raise ValueError("GSConnect's Wayland clipboard is unavailable. Use Text or link.")
        time.sleep(.32)
        if local_clip()!=initial: raise ValueError("Clipboard changed. Try Push again.")
        activate(path,key)
        return "Push requested. If already synced, GSConnect skips duplicates."
    result(path,"Checking the last clipboard sent by your phone…",key)
    activate(path,key)
    for _ in range(6):
        time.sleep(.15)
        if (value:=local_clip()) and value!=initial:
            return "Desktop clipboard updated."
    return "No change. Tap Send clipboard in Android Quick Settings, then Pull."

def choose_files(name):
    qt,app=dialog()
    opts=qt.QFileDialog.Option.DontUseNativeDialog
    paths,_=qt.QFileDialog.getOpenFileNames(None,"Send files to "+name,str(Path.home()),"All files (*)",options=opts)
    return list(dict.fromkeys(paths))

def send_files(phone,paths):
    if not paths: return "Selection cancelled."
    files=[Path(p) for p in paths]
    for f in files:
        if not f.is_absolute() or not f.is_file() or not os.access(f,os.R_OK):
            raise ValueError("Select only readable local files. Nothing was queued.")
    for i,f in enumerate(files):
        try:
            activate(phone["path"],"shareFile",(f.as_uri(),False))
        except (GLib.Error,ValueError):
            raise ValueError(f"Queued {i} of {len(files)}. Check GSConnect and retry the remaining files.") from None
    return f"Queued {len(files)} file(s). Check GSConnect notifications for delivery."


def snapshot():
    services = names()
    if APP not in services:
        return {"status":"GSConnect is stopped", "phones":[]}
    objects = call(APP, ROOT, DB+".ObjectManager", "GetManagedObjects")[0]
    devices = [(path, ob[APP+".Device"]) for path,ob in objects.items() if APP+".Device" in ob]
    devices = [(path,p) for path,p in devices if p.get("Paired") and p.get("Type") in ("phone","tablet","smartphone",None)]
    phones = []
    for path, p in devices:
        name = p["Name"]
        phone = dict(path=path,name=name,online=p["Connected"],actions=[],players=[],level=-1,
                     charging=False,network="",strength=-1,seconds=0,mounted=False,activity=action_status(path))
        phones.append(phone)
        if not phone["online"]:
            continue
        try:
            actions = call(APP, path, "org.gtk.Actions", "DescribeAll")[0]
        except Exception:
            actions = {}
        phone["actions"] = sorted(k for k,v in actions.items() if k in ACTIONS and v[0])
        if "mount" in phone["actions"] or "unmount" in phone["actions"]:
            phone["mounted"]=bool(mounted_root(path))
        for key in ("battery", "connectivityReport"):
            states = actions.get(key,(False,"",[]))[2]
            if not states or len(states[0]) != 4:
                continue
            a,_,b,c = states[0]
            if key == "battery":
                phone.update(level=b,charging=a,seconds=c)
            else:
                phone.update(network=a,strength=b)
        for service in services:
            if not service.startswith(PREFIX):
                continue
            # GSConnect concatenates the ASCII-normalized device name and player name.
            matches = [entry for entry in devices if service.startswith(PREFIX + re.sub(r"[^A-Za-z0-9_]","",entry[1]["Name"]))]
            if len(matches)!=1 or matches[0][0]!=path:
                continue
            try:
                phone["players"].append(player_data(service))
            except (GLib.Error,ValueError,TypeError,KeyError):
                pass  # optional player disappeared or returned incomplete metadata
        phone["players"].sort(key=lambda x:(not x["playing"],x["bus"]))
    phones.sort(key=lambda p:(not p["online"],MODEL.upper() not in p["name"].upper(),p["name"]))
    return dict(status="Pair a phone in GSConnect" if not phones else "Ready", phones=phones)

def watch():
    # Emit immediately, even if a particular signal subscription is unavailable.
    global bus
    loop=GLib.MainLoop()
    pending=0
    previous=None
    subscribed=None
    owners=set()
    def emit():
        nonlocal pending,previous,subscribed
        pending=0
        try:
            conn=connect_session()
            if subscribed is not conn:
                subscribed=conn
                for sender,iface,signal,path in [
                        (DB,DB,"NameOwnerChanged","/org/freedesktop/DBus"),
                        (APP,DB+".ObjectManager",None,ROOT),(APP,"org.gtk.Actions","Changed",None),
                        (APP,PROPS,"PropertiesChanged",None),(None,PROPS,"PropertiesChanged",MPATH)]:
                    try:
                        conn.signal_subscribe(sender,iface,signal,path,None,Gio.DBusSignalFlags.NONE,event,None)
                    except Exception as e:
                        print("Subscription:",str(e)[:150],file=sys.stderr)
                conn.connect("closed", lambda *_: schedule())
            result=snapshot()
            if result.get("error"): result["error"]=str(result["error"])[:160]
            owners.clear()
            for p in result["phones"]:
                for m in p["players"]:
                    try:
                        owners.add(call(DB,"/org/freedesktop/DBus",DB,"GetNameOwner","(s)",(m["bus"],))[0])
                    except Exception:
                        pass
        except Exception as e:
            reason=str(e).splitlines()[0][:160] if str(e) else type(e).__name__
            result={"phones":[],"status":"Retrying GSConnect","error":reason}
        result["mirror"]=mirror_status()
        result["focusBus"]=load_json(SESSION/"focus.json").get("bus","")
        if result!=previous:
            print(json.dumps(result,default=str),flush=True)
            previous=result
        return False
    def schedule(*a):
        nonlocal pending
        if not pending:
            pending=GLib.timeout_add(125,emit)
    def event(conn,sender,path,iface,signal,params,*extra):
        if iface==DB:
            name=params.get_child_value(0).get_string()
            if name!=APP and not name.startswith(PREFIX): return
        elif path==MPATH:
            if sender not in owners or set(params.get_child_value(1).unpack())=={"Position"}: return
        schedule()
    def reconcile():
        schedule()
        return True
    try:
        SESSION.mkdir(parents=True,exist_ok=True,mode=0o700)
        monitor=Gio.File.new_for_path(str(SESSION)).monitor_directory(Gio.FileMonitorFlags.NONE,None)
        monitor.connect("changed",schedule)
    except Exception as e:
        print("Status monitor:",str(e)[:130],file=sys.stderr)
    volumes=Gio.VolumeMonitor.get()
    for signal in ("mount-added","mount-removed","mount-changed"):
        volumes.connect(signal,schedule)
    emit()
    # Runs only while the dashboard or widget is in use. Recovers missed signals.
    GLib.timeout_add_seconds(12,reconcile)
    loop.run()


def dialog():
    from PyQt6 import QtWidgets as qt
    app=qt.QApplication.instance() or qt.QApplication(["Orbit Phone"])
    app.setStyle("Fusion")
    app.setStyleSheet("""QWidget {background:#171a1c;color:#eef3ef;font-size:15px}
        QDialog {padding:10px} QLineEdit,QComboBox,QPlainTextEdit,QPushButton {
        padding:9px;border-radius:9px;background:#2a3130;min-width:84px}
        QPushButton:hover,QPushButton:default {background:#b5ebcc;color:#11221a}""")
    return qt,app

import fcntl, hashlib, ipaddress, tempfile
from urllib.parse import urlparse
SESSION=Path("/run/user")/str(os.getuid())/"orbit-phone"
PREFS=Path(os.environ.get("XDG_STATE_HOME",Path.home()/".local/state"))/"orbit-phone"/"hotspot.json"
NOTES=SESSION/"mirror.json"
DEFAULTS={"quality":0,"audio":True,"dark":False}
MODEL=os.environ.get("ORBIT_PHONE_MODEL", "").strip()

def load_json(path):
    try:
        data=json.loads(path.read_text())
        return data if isinstance(data,dict) else {}
    except (OSError,ValueError):
        return {}

def write_json(path,data):
    path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    with tempfile.NamedTemporaryFile(mode="w",dir=path.parent,delete=False) as f:
        json.dump(data,f)
    os.replace(f.name,path)

def report(message,busy=False):
    write_json(NOTES,dict(message=message,busy=busy,stamp=time.time()))

def mirror_status():
    prefs=load_json(PREFS)
    out={k:prefs.get(k,v) for k,v in DEFAULTS.items()}
    note=load_json(NOTES)
    if time.time()-note.get("stamp",0)<(55 if note.get("busy") else 90):
        out.update(note)
    return out

def run_adb(*args,deadline=6):
    sdk=Path.home()/"Android/Sdk/platform-tools/adb"
    adb=str(sdk) if sdk.is_file() else shutil.which("adb")
    if not adb: raise ValueError("ADB is missing.")
    p=subprocess.run([adb,*args],text=True,capture_output=True,timeout=deadline)
    if p.returncode: raise ValueError("ADB lost the phone. Check debugging approval and the connection.")
    return p.stdout.strip()

def authorized():
    out={}
    for line in run_adb("devices","-l").splitlines():
        fields=line.split()
        if len(fields)<2 or fields[1]!="device" or fields[0].startswith(("emulator-","-")): continue
        out[fields[0]]=next((s[6:] for s in fields if s.startswith("model:")),"")
    return out

def check_device(serial,prefs):
    model=run_adb("-s",serial,"shell","getprop","ro.product.model")
    if model!=MODEL: raise ValueError("This is not the configured Android model. Set ORBIT_PHONE_MODEL to the expected device model.")
    ident=run_adb("-s",serial,"shell","getprop","ro.serialno")
    if not ident or ident=="unknown":
        raise ValueError("Cannot verify the phone. Retry with USB.")
    fingerprint=hashlib.sha256(ident.encode()).hexdigest()
    if prefs.get("device") and prefs["device"]!=fingerprint:
        raise ValueError("This is a different phone. Verify the device address.")
    return fingerprint

def wired(prefs):
    if not MODEL: raise ValueError("Set ORBIT_PHONE_MODEL to your Android model first.")
    candidates=[s for s,m in authorized().items()
                if ":" not in s and "._adb" not in s and m in ("",MODEL)]
    if len(candidates)!=1:
        raise ValueError("Connect one phone by USB, unlock it and allow debugging.")
    usb=candidates[0]
    fingerprint=check_device(usb,prefs)
    if hashlib.sha256(usb.encode()).hexdigest()!=fingerprint:
        raise ValueError("Choose a USB data cable and authorize this computer.")
    return usb,fingerprint

def wifi_route():
    routes=json.loads(subprocess.check_output(["ip","-j","-4","route","show","default"],text=True,timeout=3))
    for row in sorted(routes,key=lambda r:r.get("metric",0)):
        dev=row.get("dev","")
        if not re.fullmatch(r"[\w.-]+",dev) or not (Path("/sys/class/net")/dev/"wireless").exists():
            continue
        if not row.get("gateway"): continue
        ip=ipaddress.IPv4Address(row["gateway"])
        if not any(ip in ipaddress.ip_network(net) for net in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16")): continue
        active=subprocess.check_output(["nmcli","-t","-f","UUID,DEVICE","connection","show","--active"],
                                       timeout=4,text=True)
        uuid=next((line.split(":",1)[0] for line in active.splitlines() if line.endswith(":"+dev)),"")
        if re.fullmatch(r"[0-9a-fA-F-]{36}",uuid):
            return str(ip),uuid
    raise ValueError("Join the phone hotspot on this computer first.")

def paired_gateway(ip):
    # Allow the existing GSConnect link to bootstrap the first cable-free reconnect.
    try:
        for p in snapshot()["phones"]:
            if not MODEL or not p["online"] or p["name"]!=MODEL: continue
            for ident in Gio.Settings.new(APP).get_strv("devices"):
                if ROOT+"/Device/"+re.sub(r"\W+","_",ident)!=p["path"]: continue
                cfg=Gio.Settings.new_with_path(APP+".Device","/org/gnome/shell/extensions/gsconnect/device/"+ident+"/")
                if cfg.get_boolean("paired") and urlparse(cfg.get_string("last-connection")).hostname==ip:
                    return True
    except Exception:
        pass
    return False

def tcp_target(mode,prefs):
    ip,profile=wifi_route()
    target=ip+":5555"
    if mode=="setup":
        usb,fp=wired(prefs)
        addresses=run_adb("-s",usb,"shell","ip","-o","-4","addr","show")
        if ip not in re.findall(r"\binet\s+([0-9.]+)/",addresses):
            raise ValueError("this computer must be on this phone hotspot. Check Wi-Fi.")
        report("Enabling TCP 5555 on the phone…",True)
        reply=run_adb("-s",usb,"tcpip","5555",deadline=9)
        if "restarting" not in reply.lower(): raise ValueError("USB setup failed. Check debugging approval.")
        prefs.update(device=fp,profile=profile)
        write_json(PREFS,prefs)
        time.sleep(1.25)
    elif prefs.get("profile")!=profile and not paired_gateway(ip):
        raise ValueError("Join the phone hotspot and use USB setup once.")
    report("Connecting to the phone hotspot…",True)
    for i in range(5 if mode=="setup" else 2):
        try:
            if target not in authorized():
                if wifi_route()!=(ip,profile): raise ValueError("Wi-Fi changed. Retry on the hotspot.")
                run_adb("connect",target,deadline=4)
            if target in authorized(): break
        except subprocess.TimeoutExpired:
            pass
        time.sleep(.65)
    else:
        raise ValueError("TCP 5555 is unavailable. Plug in USB and run USB setup.")
    try:
        fp=check_device(target,prefs)
    except Exception:
        run_adb("disconnect",target)
        raise
    prefs.update(device=fp,profile=profile)
    write_json(PREFS,prefs)
    return target


# Orbit Campus. Keep classic TCP restricted to the verified hotspot.
def network():
    active=subprocess.check_output(['nmcli','-t','-f','UUID,DEVICE','connection','show','--active'],text=True,timeout=4)
    for entry in active.splitlines():
        uuid,_,dev=entry.partition(':')
        if re.fullmatch('[a-fA-F0-9-]{36}',uuid) and re.fullmatch(r'[\w.-]+',dev) and (Path('/sys/class/net')/dev/'wireless').exists():
            return uuid,dev
    raise ValueError('Connect this computer to Wi-Fi first.')

def address(text,dev):
    try: a=ipaddress.IPv4Address(text.strip())
    except ValueError: raise ValueError('Enter the phone Wi-Fi IPv4 address.') from None
    if a.is_multicast or a.is_loopback or a.is_unspecified or a.is_reserved:
        raise ValueError('Use the phone Wi-Fi address.')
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
            if MODEL and p['online'] and MODEL.upper() in p['name'].upper():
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
            report('Checking the phone…',True)
            if mode=='campus': return campus(data)
            if mode=='disconnect':
                candidates=[]
                saved=prefs.get('campus',{}).get('target')
                for target in authorized():
                    if signed_service(target,prefs) or target==saved or target.endswith(':5555'):
                        try:check_device(target,prefs)
                        except ValueError:continue
                        candidates.append(target)
                if not candidates:raise ValueError('No active network connection for the phone.')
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

def action(key,path="",player=""):
    if key in ("mirror","setup","usb","tcpOff","audio","dark","quality"):
        return mirror_task(key)
    if key in ("preferences","refresh"):
        return subprocess.run(["gapplication","action",APP,key],check=True,timeout=6)
    arg=None
    if key=="share":
        device=selected(path)
        if "shareFile" not in device["actions"]: raise ValueError("Enable Share on both devices.")
        paths=choose_files(device["name"])
        if not paths: return "Selection cancelled."
        device=selected(path)
        if "shareFile" not in device["actions"]: raise ValueError("Sharing is no longer available.")
        return send_files(device,paths)
    if key=="compose":
        qt,app=dialog()
        arg,ok=qt.QInputDialog.getMultiLineText(None,"Orbit Phone","Send text or a web link to the selected phone")
        if not ok or not arg.strip(): return
        if len(arg)>16000: raise ValueError("Please share long text as a file.")
        key="shareUri" if re.fullmatch(r"https?://\S+",arg.strip()) else "shareText"
        if key=="shareUri": arg=arg.strip()
    p=selected(path)
    if key in ("browse","mount","unmount"):
        return storage(p,key)
    if key=="shareUri" and key not in p["actions"] and "shareText" in p["actions"]: key="shareText"
    if key in ("PlayPause","Next","Previous","louder","quieter"):
        m=next((m for m in p["players"] if m["bus"]==player),None)
        if not m or key not in m["controls"]: raise ValueError("This player is no longer available.")
        if key in ("louder","quieter"):
            vol=max(0,min(100,m["volume"]+(5 if key=="louder" else -5)))
            call(player,MPATH,PROPS,"Set","(ssv)",(PLAYER,"Volume",GLib.Variant("d",vol/100)))
        else:
            call(player,MPATH,PLAYER,key)
        return
    if key not in ACTIONS or key not in p["actions"]:
        raise ValueError("Enable the corresponding plugin on both devices.")
    if key=="ping": arg=""
    if key in ("clipboardPush","clipboardPull"): return clipboard(p,key)
    activate(path,key,arg)
    return {"muteCall":"Silence requested for an incoming ring only.",
            "shareText":"Text handed to GSConnect.","shareUri":"Link handed to GSConnect.",
            "ping":"Ping requested.","ring":"Find phone requested."}.get(key)

def selected(path):
    p=next((p for p in snapshot()["phones"] if p["path"]==path and p["online"]),None)
    if not p: raise ValueError("Phone disconnected. Reconnect it in GSConnect.")
    return p

def perform(key,path="",player=""):
    if key not in ("mount","unmount","browse","clipboardPush","clipboardPull","share","compose","ping","ring","muteCall"):
        return action(key,path,player)
    SESSION.mkdir(parents=True,exist_ok=True,mode=0o700)
    group="storage" if key in ("browse","mount","unmount") else "clipboard" if key.startswith("clipboard") else key
    with action_file(path).with_suffix("."+group+".lock").open("a") as lock:
        try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError: return
        try:
            msg=action(key,path,player)
            if msg: result(path,msg)
        except Exception as exc:
            msg=str(exc) if isinstance(exc,ValueError) else "Action failed. Check the GSConnect connection and plugins."
            result(path,msg,error=True)
            raise ValueError(msg) from None

def runtime(argv):
    try:
        if argv==["campus"]: mirror_task("campus",json.loads(sys.stdin.readline(512)))
        elif argv and argv[0] in ("mirror","lock","disconnect"): mirror_task(argv[0],extra=argv[1:])
        elif argv==["watch"]: watch()
        elif argv==["status"]: print(json.dumps(snapshot(),indent=2))
        elif argv and argv[0]=="do": perform(*argv[1:])
        else: raise ValueError("Expected watch, status or do.")
    except Exception as exc:
        if argv==["watch"]:
            print(json.dumps({"status":"Restarting phone service","error":str(exc)[:140],"phones":[]}),flush=True)
        elif argv and argv[0]=="do" and shutil.which("notify-send"):
            subprocess.run(["notify-send","Orbit Phone",str(exc)[:220]])
        print(str(exc),file=sys.stderr)
        return 1
    return 0


if __name__=="__main__": sys.exit(runtime(sys.argv[1:]))
