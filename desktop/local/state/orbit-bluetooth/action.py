#!/usr/bin/python3
"""Local Caelestia Bluetooth repair. Install without sudo, or use --check / --undo."""
import html,os,sys,time,tempfile,subprocess as sp,json,re,shutil,hashlib,fcntl
from pathlib import Path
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

if __name__ == "__main__":
    try:
        require(sys.argv[1:2] == ["--action"], "Expected --action")
        action(*sys.argv[2:])
    except Exception as e:
        notify("Bluetooth action failed. "+str(e))
        sys.exit(1)
