"""One request per visible gadget refresh. No daemon, shell expansion or stored credentials."""
from pathlib import Path
import sys
if __name__=="__main__" and sys.argv[1:]==["watch-clips"]:
    # Block in the kernel. Watch metadata only, never read the history file.
    import ctypes,os,struct
    libc=ctypes.CDLL(None)
    directory=Path(os.getenv("XDG_CACHE_HOME",Path.home()/".cache"))/"cliphist"
    fd=libc.inotify_init1(os.O_CLOEXEC)
    if fd<0 or libc.inotify_add_watch(fd,os.fsencode(directory),0x8|0x80|0x200|0x400|0x800)<0:
        sys.exit(1)
    print("ready",flush=True)
    while True:
        buf=os.read(fd,65536)
        pos=0
        while pos<len(buf):
            _,mask,_,n=struct.unpack_from("iIII",buf,pos)
            pos+=16
            if mask & (0x400|0x800|0x8000):sys.exit(1)
            if buf[pos:pos+n].rstrip(b"\0")==b"db" or mask&0x4000:print("change",flush=True)
            pos+=n
import sys, json, os, re, time, datetime as dt, subprocess as sp, shutil, urllib.request as req, urllib.parse as url, hashlib, tempfile, socket, zoneinfo, concurrent.futures, signal
home=Path.home()
state=Path(os.getenv("XDG_STATE_HOME",home/".local/state"))
base=Path(os.getenv("DWC_CONFIG_DIR",home/".config/desktop-widget-control"))/"pixel-data"
def read(p,default=None):
    try:return json.loads(p.read_text())
    except (OSError,ValueError):return {} if default is None else default
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    with tempfile.NamedTemporaryFile(mode="w",dir=p.parent,delete=False) as f:json.dump(v,f)
    os.replace(f.name,p)
def cmd(*args,timeout=5,content=None,check=True):
    return sp.run(args,input=content,capture_output=True,text=True,timeout=timeout,check=check).stdout.strip()
def launch(*args):
    if not shutil.which(args[0]):raise ValueError("Install "+args[0])
    sp.Popen(args,stdin=sp.DEVNULL,stdout=sp.DEVNULL,stderr=sp.DEVNULL,start_new_session=True)
def fetch(site,body=None):
    data=json.dumps(body).encode() if body else None
    r=req.Request(site,data,headers={"User-Agent":"Orbit-DWC/1.0","Content-Type":"application/json"})
    with req.urlopen(r,timeout=8) as f:return json.loads(f.read(4000000))
def dur(ms):
    n=int(ms/60000)
    return f"{n//60}h {n%60}m" if n>=60 else f"{n}m"
def slug(s):
    if not re.fullmatch(r'[a-zA-Z0-9._-]{1,100}',s) or s in ('.','..'):raise ValueError("Enter a valid username in DWC")
    return s
def daylabel(t):return dt.datetime.fromtimestamp(t).strftime("%a %d · %H:%M")
def plain(path):
    try:return Path(path).read_text().strip()
    except OSError:return ""
def calendar(tasks=False):
    import gi
    gi.require_version("ECal","2.0")
    from gi.repository import ECal,EDataServer as E,ICalGLib as IC
    reg=E.SourceRegistry.new_sync(None)
    ext=E.SOURCE_EXTENSION_TASK_LIST if tasks else E.SOURCE_EXTENSION_CALENDAR
    now=time.time()
    events=[]
    for source in reg.list_enabled(ext):
        label=source.get_display_name()
        if tasks and cfg.get('sourceName','').lower() not in label.lower():continue
        try:
            c=ECal.Client.connect_sync(source,ECal.ClientSourceType.TASKS if tasks else ECal.ClientSourceType.EVENTS,2,None)
            if tasks and op=='done' and source.get_uid()==arg:
                obj=c.get_object_sync(act[2],None,None)[1]
                if sp.run(["zenity","--question","--no-markup","--text=Complete this task? "+(obj.get_summary() or label)],timeout=45).returncode!=0:continue
                obj.set_status(IC.PropertyStatus.COMPLETED)
                obj.set_percentcomplete(100)
                c.modify_object_sync(obj,ECal.ObjModType.THIS,ECal.OperationFlags.NONE,None)
            if tasks:
                for comp in c.get_object_list_as_comps_sync('(not (is-completed?))',None)[1][:40]:
                    obj=comp.get_icalcomponent()
                    if obj.get_status()!=IC.PropertyStatus.COMPLETED:
                        row(obj.get_summary() or label,"Complete",["done",source.get_uid(),obj.get_uid()])
            else:
                def add(obj,start,end,*rest):
                    t=start.as_timet()
                    if t>=now:events.append((t,obj.get_summary() or label))
                    return True
                c.generate_instances_sync(int(now),int(now+86400*7),None,add,None)
        except Exception:
            if tasks and op=="done" and source.get_uid()==arg:raise ValueError("Could not complete this task")
    return sorted(events)
def weather():
    p=cfg.get('place')
    if not p:raise ValueError("Choose a city in DWC")
    loc="latitude="+str(float(p['lat']))+"&longitude="+str(float(p['lon']))
    w=fetch("https://api.open-meteo.com/v1/forecast?"+loc+"&current=temperature_2m,relative_humidity_2m,uv_index&daily=sunrise,sunset&timezone=auto&forecast_days=1")
    cur=w["current"]
    show(note=p["name"]+" · Open-Meteo")
    if kind=="air":
        a=fetch("https://air-quality-api.open-meteo.com/v1/air-quality?"+loc+"&current=us_aqi,pm2_5")["current"]
        show(big=str(a['us_aqi'])+" US AQI",note=p["name"]+" · CAMS / Open-Meteo")
        row("PM2.5",str(a['pm2_5'])+" µg/m³");row("UV index",cur.get("uv_index","—"));row("Humidity",str(cur['relative_humidity_2m'])+"%")
    elif kind=="sun":
        r,s=[dt.datetime.fromisoformat(w['daily'][key][0]) for key in ['sunrise','sunset']]
        t=dt.datetime.fromisoformat(cur['time'])
        show(big=dur((s-r).total_seconds()*1000)+" daylight",progress=(t-r)/(s-r))
        row("Sunrise",r.strftime("%H:%M"));row("Sunset",s.strftime("%H:%M"))
    else:show(big=str(cur['temperature_2m'])+"°  ·  "+p['name'])
def contest_data(platform):
    if platform=="Codeforces":
        return [(v["startTimeSeconds"],v['name'],"https://codeforces.com/contest/"+str(v["id"])) for v in fetch("https://codeforces.com/api/contest.list?gym=false")['result'] if v['phase']=="BEFORE"]
    if platform=="CodeChef":
        return [(dt.datetime.fromisoformat(v['contest_start_date_iso']).timestamp(),v['contest_name'],"https://www.codechef.com/"+slug(v['contest_code'])) for v in fetch("https://www.codechef.com/api/list/contests/all")["future_contests"]]
    return [(v['startTime'],v['title'],"https://leetcode.com/contest/"+slug(v['titleSlug'])) for v in fetch("https://leetcode.com/graphql/",{"query":"{ allContests { title titleSlug startTime } }"})["data"]["allContests"] if v['startTime']>time.time()]
def confirm_rate(out,old,new):
    if not re.fullmatch(r'[A-Za-z0-9_.-]+',out) or any(not re.fullmatch(r'\d+x\d+@[0-9.]+Hz',x) for x in (old,new)):return
    def apply(mode,test=False):
        cmd('wlr-randr',*(['--dryrun'] if test else []),'--output',out,'--mode',mode)
    keep=False
    try:
        apply(old,True);apply(new,True);apply(new)
        keep=sp.run(["zenity","--question","--timeout=12","--text=Keep "+new+" on "+out+"?"],timeout=15).returncode==0
    finally:
        if not keep:apply(old)
def gadgets():
    if op=="open" and url.urlparse(arg).scheme=="https":launch("xdg-open",arg)
    if kind=="glance":
        show(big=now.strftime("%a, %d %B"))
        if cfg.get('place'):
            try:weather()
            except Exception:show(note="Weather unavailable")
        for l in lines:row(l,"Reminder")
        try:
            for t,n in calendar()[:4]:row(n,daylabel(t),["calendar"])
        except Exception:pass
        if op=='calendar':launch("gnome-calendar")
        if not rows:row("Open calendar","Agenda",["calendar"])
    elif kind in ('screen','coding'):
        data=read(state/"orbit-screen-time/usage.json").get(today,{})
        apps={k[1:] or "Desktop":v for k,v in data.get('apps',{}).items() if kind=="screen" or any(l.lower() in k.lower() for l in lines)}
        show(big=dur(sum(apps.values())),note="Today · foreground time")
        if kind=="screen":show(series=[v/3600000 for v in data.get("hours",[])])
        for k,v in sorted(apps.items(),key=lambda x:-x[1]):row(k,dur(v))
    elif kind=="tasks":
        calendar(True)
        show(note="GNOME task lists · tap Complete to finish" if rows else "No open tasks · check GNOME Online Accounts")
        row("Google Tasks","Open",["open","https://tasks.google.com/"])
    elif kind=="keep":
        row("Google Keep","Open",["open","https://keep.google.com/"])
        for l in lines:
            name,_,link=l.partition('|')
            if link.strip().startswith("https://keep.google.com/"):row(name,"Note",["open",link.strip()])
    elif kind=="focus":
        def dnd(k):return cmd("qs","ipc","-c","caelestia","call","notifs",k)
        if op=="toggle":dnd("toggleDnd")
        active='true' in dnd('isDndEnabled').lower()
        show(big="Focus on" if active else "Focus off")
        row("Do not disturb","Disable" if active else "Enable",["toggle"])
    elif kind=="countdown":
        try:t=dt.datetime.fromisoformat(cfg['date'].strip())
        except Exception:raise ValueError("Set a date · YYYY-MM-DD HH:MM")
        n=int((t-now).total_seconds())
        show(big=f"{n//86400}d {n//3600%24}h {n//60%60}m" if n>0 else "Reached",note=cfg['title']+" · "+str(t)[:16])
    elif kind=="habits":
        hist=read(db);day=hist.setdefault(today,[])
        if op=="mark" and arg in lines:
            day.remove(arg) if arg in day else day.append(arg)
            write(db,dict(sorted(hist.items())[-366:]))
        for l in lines:
            streak=0
            for i in range(366):
                if l not in hist.get((now-dt.timedelta(days=i)).date().isoformat(),[]):break
                streak+=1
            row(l,("✓ "+str(streak)+"d" if l in day else "Mark"),["mark",l])
        show(note=str(len(set(lines)&set(day)))+" / "+str(len(lines))+" today")
    elif kind=="classes":
        for l in lines:
            m=re.match(r'(\w+)\s+(\d\d?:\d\d)-(\d\d?:\d\d)\s+(.+)',l)
            if not m or m[1].lower()[:3]!=now.strftime("%a").lower():continue
            a,b=m[2].zfill(5),m[3].zfill(5);t=now.strftime("%H:%M")
            if t<b:row(m[4],dur((dt.datetime.strptime(b,'%H:%M')-dt.datetime.strptime(t,'%H:%M')).seconds*1000)+" left" if a<=t else a)
        show(note="Today · "+now.strftime("%A") if rows else "No more classes · use Mon 09:00-10:00 Course")
    elif kind=="clips":
        tr=request.get("lang")=="tr"
        def label(en,other):return other if tr else en
        for l in lines:row(l,label("Pinned","Sabit"),["pin",l])
        if op in ("clip","pin"):
            if op=="pin" and arg in lines:raw=arg.encode()
            elif op=="clip" and re.fullmatch(r"[0-9]+",arg):
                try:raw=sp.check_output(["cliphist","decode",arg],timeout=4,stderr=sp.DEVNULL)
                except sp.CalledProcessError:raise ValueError(label("Entry expired · refresh","Kayıt silindi · yenile"))
            else:raise ValueError(label("Invalid selection","Geçersiz seçim"))
            if not raw:raise ValueError(label("Empty selection","Boş seçim"))
            # wl-copy forks a serving process. Do not leave the QML pipes open.
            sp.run(["wl-copy"],input=raw,stdout=sp.DEVNULL,stderr=sp.DEVNULL,check=True,timeout=5)
            show(copied=True)
        history=sp.run(["cliphist","list"],capture_output=True,timeout=5)
        if history.returncode:show(note=label("History unavailable · refresh","Geçmiş kullanılamıyor · yenile"))
        for l in history.stdout.split(b"\n",12)[:12]:
            k,sep,t=l.partition(b"\t")
            if sep and k.strip().isdigit():
                row(t.decode("utf8","replace")[:100],label("Copy","Kopyala"),["clip",k.strip().decode()])
        if not rows and not history.returncode:show(note=label("Copy text or an image to begin","Metin veya resim kopyalayın"))
    elif kind=="contests":
        platforms=['Codeforces','CodeChef','LeetCode'] if cfg['platform']=='all' else [cfg['platform']]
        allc=[];failed=[]
        with concurrent.futures.ThreadPoolExecutor(3) as pool:
            jobs={k:pool.submit(contest_data,k) for k in platforms}
            for k,j in jobs.items():
                try:allc.extend(j.result())
                except Exception:failed.append(k)
        show(note="Unavailable · "+", ".join(failed) if failed else "Upcoming · local time")
        for t,n,link in sorted(allc)[:24]:row(n,daylabel(t),["open",link])
    elif kind=="codeforces":
        h=slug(cfg['handle']);api="https://codeforces.com/api/"
        v=fetch(api+"user.info?handles="+h)['result'][0]
        show(big=str(v.get("rating","Unrated")),note=v.get("rank",h))
        row("Profile",h,["open","https://codeforces.com/profile/"+h]);row("Peak rating",v.get('maxRating','—'))
        time.sleep(2.1)
        for s in fetch(api+"user.status?handle="+h+"&count=5")['result']:row(s["problem"]["name"],s.get("verdict","Pending"))
    elif kind=="leetcode":
        h=slug(cfg["handle"])
        d=fetch("https://leetcode.com/graphql/",{"query":'query($u:String!){ matchedUser(username:$u){submitStatsGlobal{acSubmissionNum{difficulty count}} userCalendar{streak}} activeDailyCodingChallengeQuestion{link question{title}}}',"variables":{"u":h}})["data"]
        u=d["matchedUser"];stats=u['submitStatsGlobal']['acSubmissionNum']
        show(big=str(stats[0]['count'])+" solved",note=str(u['userCalendar']['streak'])+" day streak")
        q=d["activeDailyCodingChallengeQuestion"];row(q['question']['title'],"Daily",["open","https://leetcode.com"+q['link']])
        for v in stats[1:]:row(v['difficulty'],v['count'])
    elif kind=="github":
        repo=cfg.get('repo','')
        path="repos/"+"/".join(slug(p) for p in repo.split('/'))+"/events" if repo else "users/"+slug(cfg["handle"])+"/events/public"
        for v in fetch('https://api.github.com/'+path+'?per_page=16'):
            pl=v['payload'];item=pl.get("issue") or pl.get("pull_request") or {}
            name=v["repo"]["name"]
            row(item.get("title",name),v["type"].replace("Event",""),["open",item.get("html_url","https://github.com/"+name)])
        show(note="Public GitHub activity")
    elif kind=="projects":
        for l in lines:
            p=Path(l).expanduser().absolute()
            if op=="project" and arg==l and p.is_dir():launch("code",str(p))
            row(p.name,"Open" if p.is_dir() else "Missing",["project",l])
    elif kind=="services":
        for l in lines:
            if not l.isdigit() or not 0<int(l)<65536:continue
            with socket.socket() as s:
                s.settimeout(.3);row("localhost:"+l,"Online" if not s.connect_ex(("127.0.0.1",int(l))) else "Offline")
        if shutil.which("docker"):
            for l in cmd("docker","ps","--format","{{.Names}}",check=False).splitlines():row(l,"Docker")
    elif kind=="terminal":
        if op=="exec" and arg in lines:
            if sp.run(["zenity","--question","--no-markup","--title=Run terminal command?","--text="+arg],timeout=60).returncode==0:
                launch("ptyxis","--new-window","--","bash","-c",arg+'; exec bash')
        for l in lines:row(l,"Run…",["exec",l])
    elif kind=="devices":
        for d in cmd("upower","-e").splitlines():
            if 'DisplayDevice' in d:continue
            v=dict(x.strip().split(':',1) for x in cmd("upower","-i",d).splitlines() if ':' in x)
            if 'percentage' in v:row(v.get("model",d.split('/')[-1]),v["percentage"])
        try:
            from orbit_phone import snapshot
            for v in snapshot()["phones"]:
                if v['online']:row(v["name"],str(v["level"])+"%" if v['level']>=0 else "Connected")
        except Exception:pass
    elif kind=="energy":
        battery=next(Path('/sys/class/power_supply').glob('BAT*'))
        def num(k):return float(plain(battery/k) or 0)
        w=num("power_now")/1e6 or num("current_now")*num("voltage_now")/1e12
        mode=plain(battery/'status')
        hist=[v for v in read(db,[]) if v[0]>time.time()-3600]
        hist.append([time.time(),round(w,2)]);write(db,hist[-360:])
        show(big=f"{w:.2f} W",note=mode+" · "+str(int(num("capacity")))+"%",progress=num("capacity")/100)
        show(series=[v/max(.01,max(y for _,y in hist)) for _,v in hist[-32:]])
        for mins in (5,15,60):
            values=[v for t,v in hist if time.time()-t<mins*60]
            row(str(mins)+" min · sampled mean",f"{sum(values)/len(values):.2f} W")
    elif kind=="storage":
        for l in lines:
            p=Path(l).expanduser()
            if not p.exists():continue
            u=shutil.disk_usage(p)
            if not rows:show(big=f"{u.free/2**30:.1f} GiB free",progress=u.used/u.total)
            row(l,f"{100*u.used/u.total:.0f}% used",["files",l])
            if op=="files" and l==arg:launch("xdg-open",str(p.absolute()))
    elif kind=="gpu":
        paths=sorted(Path("/sys/class/drm").glob("card*/device/tile*/gt*/gtidle/idle_residency_ms"))
        before=[int(plain(p)) for p in paths];t=time.monotonic()
        if paths:time.sleep(.35)
        for p,x in zip(paths,before):
            gt=p.parents[1]
            pct=max(0,min(100,100-(int(plain(p))-x)/((time.monotonic()-t)*10)))
            row("Media engine" if gt.name=="gt1" else "Graphics engine",f"{pct:.0f}% awake")
            row(gt.name+" clock",plain(gt/"freq0/act_freq")+" MHz")
        for p in Path("/sys/class/drm").glob("card*/device/hwmon/hwmon*/temp1_input"):
            row("Temperature",f"{int(plain(p))/1000:.1f} °C")
        show(note="Intel Xe · awake time sample" if paths else "Xe counters unavailable")
    elif kind=="quick":
        wifi=cmd("nmcli","radio","wifi",check=False).strip()
        bt="Powered: yes" in cmd("bluetoothctl","show",check=False)
        if op=="wifi":cmd("nmcli","radio","wifi","off" if wifi=="enabled" else "on");wifi=cmd("nmcli","radio","wifi")
        if op=="bt":cmd("bluetoothctl","power","off" if bt else "on");bt=not bt
        row("Wi-Fi",wifi,["wifi"]);row("Bluetooth","On" if bt else "Off",["bt"])
        if shutil.which("hyprsunset"):
            if op=="warm":cmd("hyprctl","hyprsunset","temperature","4300")
            if op=="cool":cmd("hyprctl","hyprsunset","identity")
            row("Night light","4300 K",["warm"]);row("Natural colors","Reset",["cool"])
        if shutil.which("powerprofilesctl"):
            status=cmd("powerprofilesctl","get",check=False)
            if op=="power":
                cmd("powerprofilesctl","set","balanced" if status=="power-saver" else "power-saver")
                status=cmd("powerprofilesctl","get")
            if status:row("Power profile",status,["power"])
    elif kind=="mixer":
        for v in json.loads(cmd("pactl","-f","json","list","sink-inputs")):
            idx=str(v["index"]);app=v["properties"].get("application.name","Stream "+idx)
            if idx==arg and op in ("up","down","mute") and app==act[2]:
                if op=="mute":cmd("pactl","set-sink-input-mute",idx,"toggle");v["mute"]=not v["mute"]
                else:
                    gain=next(iter(v["volume"].values()))["value"]/65536
                    value=max(0,min(100,round(gain*100)+(5 if op=="up" else -5)))
                    cmd("pactl","set-sink-input-volume",idx,str(value)+"%")
                    for channel in v["volume"].values():channel['value_percent']=str(value)+"%"
            row(app,"Muted" if v['mute'] else next(iter(v["volume"].values()))["value_percent"],["mute",idx,app])
            row(app+"  −","−5%",["down",idx,app]);row(app+"  +","+5%",["up",idx,app])
        show(note="Tap app to mute" if rows else "No active audio streams")
    elif kind=="updates":
        if shutil.which("pacman"):
            proc=sp.run(["pacman","-Qu"],capture_output=True,text=True,timeout=14)
            row("Arch · cached",len(proc.stdout.splitlines()) if proc.returncode in (0,1) else "No cache")
        elif shutil.which("dnf"):
            try:
                proc=sp.run(["dnf","--cacheonly","-q","check-upgrade"],capture_output=True,text=True,timeout=14)
                n=sum(bool(re.match(r'^\S+\.(noarch|x86_64|i686|aarch64)\s',x)) for x in proc.stdout.splitlines())
                row("Fedora · cached",str(n) if proc.returncode in [0,100] else "No cache")
            except Exception:row("Fedora","Unavailable")
        if shutil.which("flatpak"):
            try:row("Flatpak",len(cmd("flatpak","remote-ls","--updates","--columns=application",timeout=15).splitlines()))
            except Exception:row("Flatpak","Offline")
        shell=home/'.config/quickshell/caelestia'
        if (shell/'.git').is_dir():
            row("Caelestia · cached",cmd("git","-C",str(shell),"rev-list","--count","HEAD..@{upstream}",check=False) or "No upstream")
        else:row("Caelestia","View releases",["open","https://github.com/caelestia-dots/shell/releases"])
        row("GNOME Software","Open",["software"])
        if op=="software":launch("gnome-software","--mode=updates")
    elif kind=="display":
        def level(*args):return cmd("qs","ipc","-c","caelestia","call","brightness",*args)
        if op in ("dim","bright"):
            level("setFor","eDP-1","+5%" if op=="bright" else "5%-")
        pct=float(level("getFor","eDP-1"))
        if pct<0:raise ValueError("Built-in display inactive")
        show(big=f"{pct*100:.0f}% brightness",progress=pct)
        row("Dim","−5%",["dim"]);row("Brighten","+5%",["bright"])
        monitors=json.loads(cmd("hyprctl","-j","monitors"))
        for m in monitors:
            w,h=m['width'],m['height']
            if m.get("transform",0)%2:w,h=h,w
            rates=[]
            for mode in m.get("availableModes",[]):
                hit=re.fullmatch(str(w)+"x"+str(h)+r"@([0-9.]+)Hz",mode)
                if hit and hit[1] not in rates:rates.append(hit[1])
            row(m['name'],str(round(m["refreshRate"]))+" Hz")
            for hz in rates:
                if abs(float(hz)-m['refreshRate'])<.5:continue
                row("Switch rate…",hz+" Hz",["rate",m["name"],hz])
                if op=="rate" and arg==m["name"] and act[2]==hz:
                    old=min(rates,key=lambda x:abs(float(x)-m["refreshRate"]))
                    if abs(float(old)-m['refreshRate'])>.5:raise ValueError('No matching original mode')
                    if not shutil.which('wlr-randr') or not shutil.which('zenity'):raise ValueError('Needs wlr-randr and Zenity')
                    launch('/usr/bin/python3',str(Path(__file__).resolve()),'rate',arg,f"{w}x{h}@{old}Hz",f"{w}x{h}@{hz}Hz")
                    show(note="Confirm the new rate within 12 seconds")
    elif kind=="workspace":
        clients=json.loads(cmd("hyprctl","-j","clients"))
        if op=="window" and any(c['address']==arg for c in clients) and re.fullmatch('0x[0-9a-fA-F]+',arg):
            cmd("hyprctl","dispatch","focuswindow","address:"+arg)
        for c in sorted(clients,key=lambda c:c["workspace"]["id"]):
            if c.get('mapped',True) and not c.get("hidden"):
                row(str(c['workspace']['name'])+"   ·   "+c['class'],"Focus",["window",c['address']])
    elif kind=="bluetooth":
        for l in cmd("bluetoothctl","devices","Paired").splitlines():
            m=re.match(r"Device ([A-F0-9:]{17}) (.+)",l)
            if not m:continue
            addr=m[1];on="Connected: yes" in cmd("bluetoothctl","info",addr)
            if op=="btlink" and arg==addr:
                cmd("bluetoothctl","disconnect" if on else "connect",addr,timeout=15)
                on="Connected: yes" in cmd("bluetoothctl","info",addr)
            row(m[2],"Disconnect" if on else "Connect",["btlink",addr])
        for v in json.loads(cmd("pactl","-f","json","list","sinks")):
            if op=="sink" and arg==v["name"]:cmd("pactl","set-default-sink",arg)
            row(v["description"],"Use output",["sink",v["name"]])
    elif kind in ("photos","wallpaper"):
        folder=Path(cfg["folder"]).expanduser()
        if not folder.is_dir():raise ValueError("Choose an image folder in DWC")
        paths=sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in ('.png','.jpg','.jpeg','.webp','.avif'))
        if not paths:raise ValueError("No pictures in this folder")
        if kind=="photos":show(image=paths[request["frame"]%len(paths)].absolute().as_uri())
        else:
            for p in paths[:200]:
                if op=="set" and p.name==arg:cmd("caelestia","wallpaper","-f",str(p.absolute()),timeout=20)
                row(p.stem,"Apply",["set",p.name])
    elif kind=="world":
        for l in lines:
            try:row(l.split('/')[-1].replace('_',' '),dt.datetime.now(zoneinfo.ZoneInfo(l)).strftime("%a %H:%M"))
            except Exception:row(l,"Check zone")
    elif kind in ("air","sun"):weather()
    elif kind=="launch":
        import gi
        from gi.repository import Gio
        apps=Gio.AppInfo.get_all()
        for l in lines:
            app=next((v for v in apps if l.lower() in (v.get_name().lower(),(v.get_id() or "").lower().removesuffix(".desktop"))),None)
            if op=="launch" and arg==l and app:app.launch([],None)
            row(l,"Launch" if app else "Not found",["launch",l])
    elif kind in ("water","break"):
        v=read(db)
        if v.get('day')!=today:v=dict(day=today,count=0,last=time.time())
        if op=="log":v.update(count=v['count']+1,last=time.time())
        if op=="snooze":v.update(last=time.time())
        left=int(cfg["minutes"]*60-(time.time()-v["last"]))
        water=kind=="water"
        if left<=0:
            if shutil.which('notify-send'):cmd('notify-send','Orbit','Time for water' if water else 'Take a short screen break')
            v["last"]=time.time();left=cfg["minutes"]*60
        write(db,v)
        show(big=str(v["count"])+(" / "+str(cfg["goal"])+" glasses" if water else " breaks"),note="Next reminder in "+str((left+59)//60)+" min")
        if water:show(progress=v["count"]/max(1,cfg["goal"]))
        row("Log water" if water else "Break taken","+1",["log"]);row("Restart timer","Reset",["snooze"])
    if kind in ('display','quick'):
        hdr=state/'orbit-hdr/hdr.py'
        if hdr.is_file():
            if op=='hdr':launch('/usr/bin/python3',str(hdr),'--toggle')
            row("HDR","Toggle",["hdr"])
def run(r):
    global request,kind,cfg,op,arg,act,now,today,lines,rows,show,row,db
    request=r;kind=r['kind'];cfg=r['cfg']
    act=r.get('action') or [];op,arg=(act+['',''])[:2]
    now=dt.datetime.now();today=now.date().isoformat()
    lines=[l.strip() for l in cfg.get('lines','').splitlines() if l.strip()]
    db=base/(hashlib.sha256(r["id"].encode()).hexdigest()[:24]+".json")
    rows=[];out=dict(rows=rows)
    def show(**kw):out.update(kw)
    def row(t,v='',a=None):rows.append(dict(t=str(t),v=str(v),a=a))
    try:gadgets()
    except FileNotFoundError as e:show(note="Missing · "+str(e.filename))
    except ValueError as e:show(note=str(e)[:80] if type(e) is ValueError else "Check data source")
    except Exception as e:show(note="Unavailable · "+type(e).__name__+" · tap refresh")
    if not rows and not out.get("note") and not out.get("image"):show(note="No items · configure in DWC")
    return out
if __name__=="__main__":
    if sys.argv[1:2]==["rate"]:
        try:confirm_rate(*sys.argv[2:])
        except Exception:launch("notify-send","Orbit","Refresh rate change failed. Check display settings.")
        sys.exit()
    signal.alarm(80)
    print(json.dumps(run(json.loads(sys.stdin.readline(131072)))),flush=True)
