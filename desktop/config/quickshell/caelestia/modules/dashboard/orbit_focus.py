#!/usr/bin/python3
import os, sys, socket
from pathlib import Path
folder=Path("/run/user")/str(os.getuid())/"orbit-phone"
sock=folder/"focus.sock"
if __name__=="__main__" and sys.argv[1:2]==["key"]:
    with socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM) as s:
        s.settimeout(.15)
        try: s.sendto(" ".join(sys.argv[2:]).encode(),str(sock))
        except (FileNotFoundError,ConnectionRefusedError):
            # Only fall back if no listener exists. Never unmute on queue saturation.
            import subprocess
            key=sys.argv[2]
            sink="@DEFAULT_AUDIO_SINK@"
            if key=="mute": subprocess.run(["wpctl","set-mute",sink,"toggle"])
            elif key in ("up","down"):
                subprocess.run(["wpctl","set-mute",sink,"0"])
                subprocess.run(["wpctl","set-volume","-l","1",sink,sys.argv[3]+"%"+("+" if key=="up" else "-")])
        except OSError: pass
    sys.exit()
import subprocess as sp, json, signal, time
import orbit_phone as p
from gi.repository import GLib, Gio, GLibUnix
recovery=folder/"pending-outputs.json"
state=folder/"focus.json"
unit="orbit-phone-focus.service"
script=str(Path(__file__).resolve())

def audio(*args):
    return sp.check_output(["pactl",*args],text=True,timeout=3,env=dict(os.environ,LC_ALL="C")).strip()

def sinks():
    return {x["name"]:x for x in json.loads(audio("-f","json","list","sinks"))}

def levels(info):
    return [str(v["value"]) for v in info["volume"].values()]

def silence(saved):
    name=audio("get-default-sink")
    info=sinks().get(name)
    if not info: return False
    if name not in saved["outputs"]:
        saved["outputs"][name]=[info["mute"],levels(info)]
        p.write_json(state,saved)
    if not info["mute"]: audio("set-sink-mute",name,"1")
    return True

def restore():
    sock.unlink(missing_ok=True)
    saved={"outputs":p.load_json(recovery).get("outputs",{})}
    saved["outputs"].update(p.load_json(state).get("outputs",{}))
    if not saved["outputs"]:
        state.unlink(missing_ok=True)
        return
    for delay in (0,.25,1):
        time.sleep(delay)
        try: current=sinks()
        except (OSError,sp.SubprocessError,ValueError): continue
        for name,(mute,vol) in list(saved["outputs"].items()):
            try:
                if name in current:
                    info=current[name]
                    if levels(info)!=vol and len(vol)==len(levels(info)):
                        audio("set-sink-volume",name,*vol)
                    if info["mute"]!=mute: audio("set-sink-mute",name,str(int(mute)))
                    del saved["outputs"][name]
            except (OSError,sp.SubprocessError): pass
        if not saved["outputs"]: break
    if saved["outputs"]:
        p.write_json(recovery,saved)
        if state.exists():
            sp.run(["notify-send","Phone Audio Focus","Reconnect missing outputs and run restore, or start focus again."])
    else:
        recovery.unlink(missing_ok=True)
    state.unlink(missing_ok=True)

def target(path,bus):
    return next((m for d in p.snapshot()["phones"] if d["online"] and d["path"]==path
                 for m in d["players"] if m["bus"]==bus and m["playing"] and "louder" in m["controls"]),None)

def owner(bus):
    return p.call(p.DB,"/org/freedesktop/DBus",p.DB,"GetNameOwner","(s)",(bus,))[0]

class Control:
    def __init__(self,path,bus):
        self.path,self.bus=path,bus
        self.last=float("-inf")
        self.previous=0
        self.saved=dict(path=path,bus=bus,outputs={})
        self.loop=GLib.MainLoop()
        self.misses=0
        self.pending=0

    def valid(self):
        try:
            if self.bus not in p.names() or owner(self.bus)!=self.sender: return False
            dev=p.call(p.APP,self.path,p.PROPS,"GetAll","(s)",(p.APP+".Device",))[0]
            if not dev.get("Connected") or not dev.get("Paired"): return False
            player=p.player_data(self.bus)
            self.misses=0
            return player["playing"] and "louder" in player["controls"]
        except GLib.Error:
            self.misses+=1
            return self.misses<3

    def check(self):
        if not self.valid(): self.loop.quit()
        return True

    def changed(self,conn,sender,path,iface,event,params,*args):
        if iface==p.DB:
            name,old,new=params.unpack()
            if name in (p.APP,self.bus) and old: self.loop.quit()
        elif path==p.MPATH:
            if sender==self.sender and "PlaybackStatus" in params.get_child_value(1).unpack():
                self.check()
        elif path==self.path: self.check()

    def adjust(self,key,step):
        m=p.player_data(self.sender)
        if not m["playing"] or "louder" not in m["controls"]:
            self.loop.quit()
            return
        now=time.monotonic()
        v=self.value if now-self.last<.35 else m["volume"]
        if key=="mute":
            if v: self.previous=v
            v=0 if v else self.previous or step
        elif key in ("up","down"):
            v=max(0,min(100,v+(step if key=="up" else -step)))
        else: return
        p.call(self.sender,p.MPATH,p.PROPS,"Set","(ssv)",(p.PLAYER,"Volume",GLib.Variant("d",v/100)))
        self.value,self.last=v,now

    def key(self,*args):
        try:
            key,step=self.socket.recv(64).decode().split()
            self.adjust(key,max(1,min(100,round(float(step)))))
        except GLib.Error:
            self.loop.quit()
        except (OSError,ValueError,OverflowError): pass
        return True

    def protect(self):
        self.pending=0
        try:
            if silence(self.saved): return False
        except (sp.SubprocessError,OSError,ValueError): pass
        self.loop.quit()
        return False

    def event(self,fd,condition):
        events=os.read(fd,65536)
        if not events:
            self.loop.quit()
            return False
        if (b"on sink " in events or b"on server " in events) and not self.pending:
            self.pending=GLib.timeout_add(50,self.protect)
        return True

    def run(self):
        if not target(self.path,self.bus): raise ValueError("Phone playback ended")
        self.sender=owner(self.bus)
        conn=p.connect_session()
        for sender,interface,event,path in [(p.DB,p.DB,"NameOwnerChanged","/org/freedesktop/DBus"),
            (p.APP,p.PROPS,"PropertiesChanged",self.path),(self.sender,p.PROPS,"PropertiesChanged",p.MPATH)]:
            conn.signal_subscribe(sender,interface,event,path,None,Gio.DBusSignalFlags.NONE,self.changed,None)
        GLib.timeout_add_seconds(4,self.check)
        GLibUnix.signal_add(GLib.PRIORITY_DEFAULT,signal.SIGTERM,self.loop.quit)
        folder.mkdir(mode=0o700,exist_ok=True)
        if state.exists() or recovery.exists(): restore()
        sock.unlink(missing_ok=True)
        with socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM) as s:
            self.socket=s
            s.bind(str(sock))
            GLib.io_add_watch(s.fileno(),GLib.PRIORITY_DEFAULT,GLib.IO_IN,self.key)
            proc=sp.Popen(["pactl","subscribe"],stdout=sp.PIPE,env=dict(os.environ,LC_ALL="C"))
            try:
                GLib.io_add_watch(proc.stdout.fileno(),GLib.PRIORITY_DEFAULT,GLib.IO_IN|GLib.IO_HUP,self.event)
                if not self.valid() or self.misses or not silence(self.saved): raise ValueError("No active phone or output")
                self.loop.run()
            finally:
                proc.terminate()
                proc.wait(timeout=2)

def main(args):
    if args==["restore"]: restore()
    elif args==["off"]:
        sp.run(["systemctl","--user","stop",unit],check=True)
    elif args[0]=="run":
        try: Control(*args[1:]).run()
        finally: restore()
    elif args[0]=="on":
        if not target(*args[1:]): raise ValueError("No phone media playing")
        sp.run(["systemd-run","--user","--collect","--quiet","--unit="+unit,
            "--property=Type=exec","--property=ExecStopPost=/usr/bin/python3 "+script+" restore",
            "/usr/bin/python3",script,"run",*args[1:]],check=True)
        for i in range(35):
            if state.exists() and sock.is_socket() and p.load_json(state).get("bus")==args[2]: return
            time.sleep(.1)
        raise ValueError("Check GSConnect and the default audio output")

if __name__=="__main__":
    try: main(sys.argv[1:])
    except Exception as e:
        sp.run(["notify-send","Phone Audio Focus",str(e)[:160]])
        raise
