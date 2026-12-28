# SPDX-License-Identifier: GPL-3.0-only
"""Orbit Studio. The UI owns the draft and the host owns file transactions."""
import csv, difflib, json, math, os, re, shutil, subprocess, sys, time
from pathlib import Path
from PyQt6.QtCore import Qt, QTimer, QUrl, QProcess, QDateTime
from PyQt6.QtGui import QColor, QPixmap, QIcon, QDesktopServices, QPainter, QPen
from PyQt6.QtWidgets import *

ROOT = Path(__file__).resolve().parent
SCHEMA = json.loads((ROOT/"docs/caelestia-2.5.json").read_text())
UNSET = object()
SENSITIVE = ("general.apps.", "session.commands.", "launcher.actions", "utilities.vpn.",
             "launcher.enableDangerousActions","lock.", "general.idle.", "paths.", "services.weatherLocation",
             "general.logo", "launcher.favouriteApps", "launcher.hiddenApps","services.defaultPlayer",
             "services.playerAliases","bar.excludedScreens","bar.workspaces.ignoredTags","bar.tray.")
ENUM = {"bar.workspaces.displayType":["Shapes","Text","Icons"],
        "bar.workspaces.specialDisplayType":["Shapes","Text","Icons"],
        "bar.workspaces.capitalisation":["Preserve","Upper","Lower"],
        "notifs.fullscreen":["On","Off"],"services.weatherUnits":["Auto","Celsius","Fahrenheit","Kelvin"],
        "services.sensorUnits":["Auto","Celsius","Fahrenheit","Kelvin"],
        "services.dataUnits":["Binary","Decimal"],"services.clockFormat":["Auto","TwelveHour","TwentyFourHour"],
        "services.gpuType":["Auto","Nvidia","Generic","None"],
        "services.lyricsBackend":["Auto","Local","LRCLIB","NetEase"]}
TEMPLATES={
 "EntryList":{"id":"","enabled":True},
 "GeneralBatteryWarnList":{"level":15,"title":"Low battery","message":"Connect a charger","critical":False},
 "GeneralIdleTimeoutList":{"enabled":True,"timeout":300,"idleAction":"lock","respectInhibitors":True},
 "IconRuleList":{"name":"","regex":"","flags":"","icon":""},
 "BarTrayIconSubList":{"id":"","icon":""},"PlayerAliasList":{"from":"","to":""},
 "LauncherActionList":{"name":"","description":"","enabled":False,"icon":"","command":[],"dangerous":True},
 "UtilitiesVpnProviderList":{"id":"","name":"","displayName":"","interface":"","connectCmd":[],"disconnectCmd":[]}}
def fail_if(cond,msg):
    if cond: raise ValueError(msg)

def parse(text):
    def invalid(x): raise ValueError("Invalid number "+x)
    return json.loads(text,parse_constant=invalid)

def dump(x):
    return json.dumps(x,ensure_ascii=False,allow_nan=False)

def get(obj,k):
    for p in k.split("."):
        if type(obj)!=dict or p not in obj:return UNSET
        obj=obj[p]
    return obj

def put(data,k,x):
    keys=k.split(".")
    for p in keys[:-1]:
        if x is UNSET and p not in data: return
        data=data.setdefault(p,{})
        fail_if(type(data)!=dict,"This path contains a non-object parent.")
    if x is UNSET: data.pop(keys[-1],None)
    else:data[keys[-1]]=x

def limits(k):
    if k.endswith(".weight"):return 1,1000
    if k.endswith(".size"):return 1,256
    if k.endswith("opacity"):return 0,1
    if k.endswith("scale"):return .1,5
    if k.endswith("UpdateInterval") or k.endswith("RescanInterval"):return 100,3600000
    if k=="services.maxVolume":return 0,1.5
    if k=="general.battery.criticalLevel":return 0,100
    if k=="lock.maxFprintTries":return 1,10
    return 0,1000000

def valid(k,x):
    fail_if(k not in SCHEMA,"Unknown option "+k)
    if x is UNSET:return
    t=SCHEMA[k]
    fail_if(len(dump(x))>131072,"Setting is too large")
    if t in ("int","double"):
        lo,hi=limits(k)
        ok=type(x) in (int,float) and (t!="int" or type(x)==int) and lo<=x<=hi
    elif t=="bool":ok=type(x)==bool
    elif t=="QString":ok=type(x)==str and "\0" not in x
    elif t=="Enum":ok=type(x)==str and x.lower() in [v.lower() for v in ENUM[k]]
    elif t=="QVariantMap":ok=type(x)==dict
    elif t=="QStringList":ok=type(x)==list and all(type(y)==str for y in x)
    else:
        ok=type(x)==list and all(type(y)==dict for y in x)
        if ok and t=="EntryList":
            ids=[a.get("id") for a in x]
            ok=all(type(a)==str and a for a in ids) and len(ids)==len(set(ids)) and all(type(a.get('enabled',True))==bool for a in x)
        if ok and t=="GeneralIdleTimeoutList":
            ok=all(type(a.get("timeout"))==int and a["timeout"]>0 and a.get("idleAction") for a in x)
    fail_if(not ok, f"Invalid {t} for {k}. Check the value and range.")

def safe_key(k):
    return k in SCHEMA and not k.startswith(SENSITIVE) and SCHEMA[k] in ("int","double","bool","Enum") and k!="enabled"

def pretty(x):
    if x is UNSET:return "Inherited"
    if type(x)==bool:return "On" if x else "Off"
    if type(x)==list:return f"{len(x)} entries"
    if type(x)==dict:return f"{len(x)} properties"
    return str(x)

def dlg(w,title,width=690,height=540):
    d=QDialog(w);d.setWindowTitle(title);d.resize(width,height)
    layout=QVBoxLayout(d);layout.setContentsMargins(18,16,18,16);layout.setSpacing(10)
    h=QLabel(title);h.setStyleSheet("font-size:19px;font-weight:650");layout.addWidget(h)
    return d,layout

def line(parent):
    row=QHBoxLayout();parent.addLayout(row);return row

def note(parent,msg):
    n=QLabel(msg);n.setWordWrap(True);n.setTextFormat(Qt.TextFormat.PlainText)
    n.setStyleSheet("color:#c4bfd5;font-size:13px");parent.addWidget(n);return n

def tree(parent,names):
    t=QTreeWidget();t.setHeaderLabels(names);t.setRootIsDecorated(False)
    t.setStyleSheet("QTreeWidget{background:#1b1c28;border:1px solid #393a4d;border-radius:10px} QTreeWidget::item{padding:6px} QHeaderView::section{background:#292a39;color:#ddd;padding:7px;border:0}")
    t.setAlternatingRowColors(False);t.setUniformRowHeights(True)
    t.header().setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch)
    parent.addWidget(t,1);return t

def versions():
    from orbit_platform import distro
    from PyQt6.QtCore import PYQT_VERSION_STR, qVersion
    rows = [distro().get("PRETTY_NAME", "Linux"), f"Python {sys.version.split()[0]}",
            f"PyQt {PYQT_VERSION_STR} · Qt {qVersion()}"]
    for tool in ("caelestia", "qs", "Hyprland"):
        try:
            result = run(tool, "--version")
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
            result = shutil.which(tool) or "not found"
        rows.append(f"{tool}: {result}")
    return "\n".join(rows)


def run(*args,timeout=4):
    p=subprocess.run(args,capture_output=True,text=True,timeout=timeout)
    fail_if(p.returncode,(p.stderr or p.stdout or "Tool failed")[-600:])
    return p.stdout.strip()

def view(w,title,text,save=False):
    d,l=dlg(w,title,780,570);box=QPlainTextEdit();box.setReadOnly(True);box.setPlainText(text);l.addWidget(box)
    if save:
        def download():
            path=QFileDialog.getSaveFileName(d,"Save",title+".txt")[0]
            if path:
                try:Path(path).write_text(text)
                except OSError as e:QMessageBox.warning(d,title,str(e))
        b=QPushButton("Save a copy");b.clicked.connect(download);l.addWidget(b)
    d.exec()

def number(parent,k,x,t):
    lo,hi=limits(k)
    row=line(parent);slider=QSlider(Qt.Orientation.Horizontal)
    spin=QSpinBox() if t=="int" else QDoubleSpinBox()
    if t=="double":spin.setDecimals(3);spin.setSingleStep(.05)
    spin.setRange(lo,hi);spin.setValue(x if type(x) in (int,float) else max(lo,1))
    upper=min(hi,max(100,int(spin.value()*2))) if hi>1000 else hi
    slider.setRange(0,1000)
    def sync(v):
        slider.blockSignals(True);slider.setValue(round(1000*(v-lo)/(upper-lo)));slider.blockSignals(False)
    slider.valueChanged.connect(lambda n:spin.setValue(round(lo+(upper-lo)*n/1000) if t=="int" else lo+(upper-lo)*n/1000))
    spin.valueChanged.connect(sync);sync(spin.value());row.addWidget(slider);row.addWidget(spin)
    return spin.value

def pretty_json(x):return json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)

class Studio:
    def __init__(self,w,api):
        self.w=w;self.o=api;self.state=api.STATE/"studio"
        self.pending={};self.rules=None;self.tabs=None
        self.favourites=set(api.num((self.state/"favourites.json").read_text(),[]) if (self.state/"favourites.json").exists() else [])
    def guard(self,fn):
        def call(*_):
            try:return fn()
            except Exception as e:self.w.warn(e)
        return call
    def button(self,l,title,fn,primary=False):
        b=self.o.button(title.replace("&","&&"),self.guard(fn),"primary" if primary else "")
        b.setAutoDefault(False);l.addWidget(b);return b
    def count(self):return len(self.pending)+int(self.rules is not None)+int(self.tabs is not None)
    def reset(self):self.pending.clear();self.rules=None;self.tabs=None
    def raw(self):return parse(self.w.raw["j"])
    def at(self,k):
        if k in self.pending:return self.pending[k]
        if "j."+k in self.w.diff():return self.w.current["j."+k]
        return get(self.raw(),k)
    def set(self,k,x):
        valid(k,x)
        key="j."+k
        if key in self.w.current and x is not UNSET:
            self.w.current[key]=x
            self.pending.pop(k,None)
            if get(self.raw(),k) is UNSET and x==self.w.orig[key]:self.pending[k]=x
        else:
            if key in self.w.current:self.w.current[key]=self.w.orig[key]
            if x==get(self.raw(),k):self.pending.pop(k,None)
            else:self.pending[k]=x
        self.w.changed()
    def prepare(self):
        diff=self.w.diff()
        out=self.o.render(self.w.raw,diff)
        if self.pending:
            j=parse(out["j"])
            for k,x in self.pending.items():
                if "j."+k in diff:continue
                if k in ("bar.statusIcons","general.idle.timeouts"):
                    prefix="icon." if k.startswith("bar") else "idle."
                    fail_if(any(key.startswith(prefix) for key in diff),"Apply the list and individual edits separately.")
                valid(k,x);put(j,k,x)
            fail_if(all(get(j,"dashboard.show"+t) is False for t in ("Dashboard","Weather","Performance","Media")),"Keep one dashboard tab visible.")
            out["j"]=pretty_json(j)+"\n"
        if self.tabs is not None:
            order=self.tabs.copy()
            if "phonePosition" in self.w.diff() and "phoneComponent" in order:
                order.remove("phoneComponent");order.insert(self.w.current["phonePosition"]-1,"phoneComponent")
            tabs=self.o.phone_tabs(out["tabs"]);lookup={m[1]:m[0] for m in tabs}
            fail_if(sorted(order)!=sorted(lookup),"Tab list changed.")
            for m,name in reversed(list(zip(tabs,order))):
                out["tabs"]=out["tabs"][:m.start()]+lookup[name]+out["tabs"][m.end():]
        if self.rules is not None:out["u"]=write_rules(out["u"],self.rules)
        return out
    def desktop_import(self):
        import desktop_import
        desktop_import.show(self)

    def home(self):
        w=self.w
        w.list.addWidget(self.o.label("Edit a setting, review the differences, then Apply. Tools marked “Now” run immediately.",self.o.muted,True))
        for title,rows in [
          ("Caelestia",[( "All 306 settings",self.browse),("Fonts & spacing",lambda:self.browse("appearance.")),("Bar & tray",lambda:self.browse("bar.")),
           ("Dashboard",lambda:self.browse("dashboard.")),("Quick toggles",lambda:self.browse("utilities.")),("Lock & session",lambda:self.browse("lock.")),
           ("Notifications",lambda:self.browse("notifs.")),("Player & services",lambda:self.browse("services.")),("Launcher",lambda:self.browse("launcher."))]),
          ("Profiles & recovery",[("Chandru’s desktop",self.desktop_import),("Review changes",self.preview),("Try for 15 seconds",self.trial),("Snapshots",self.snapshots),
           ("Export profile",self.export_profile),("Import profile",self.import_profile),("Compatibility",self.diagnostics),("Saved profiles",self.profile_editor),("Automatic profiles",self.routines),("Video editor",self.clip)]),
          ("Desktop",[("Workspace motion",self.workspace_motion),("Screen time",self.screen_time),("Wallpapers",self.wallpapers),("Palette & contrast",self.colours),("Accessibility",self.access),
            ("Widget controls",self.widgets),("Power monitor",self.battery),("Audio & network",self.system),
            ("Phone & mirror",self.phones),("Displays",self.display),("Integrations",self.modules),("Dashboard order",self.tab_editor),("Session menu",lambda:self.browse("session.")),("Gestures",lambda:w.select("Gestures"))] if not w.shell_only else [("Workspace motion",self.workspace_motion),("Wallpapers",self.wallpapers),("Contrast",self.colours),("Accessibility",self.access)]),
          ("Hyprland",[] if w.shell_only else [("Window rules",lambda:self.rules_editor("windows")),("Workspaces",lambda:self.rules_editor("workspaces")),
          ("Device settings",lambda:self.rules_editor("devices")),("Animation curves",lambda:self.rules_editor("animations")),("Keyboard & mouse",lambda:self.rules_editor("input")),("Window memory",self.memory),
          ("Shortcut list",self.cheat),("Import bindings",self.import_keys),("Gesture tester",self.gestures)])]:
            if not rows:continue
            w.heading(title)
            pane,stack=self.o.card()
            stack.setContentsMargins(10,10,10,10);stack.setSpacing(7)
            w.list.addWidget(pane)
            for i in range(0,len(rows),3):
                row=line(stack)
                for name,fn in rows[i:i+3]:
                    b=self.button(row,name,fn,name in ("All 306 settings","Review changes"))
                    b.setMinimumHeight(36)
        if self.pending:
            w.heading("Staged native overrides")
            for k,v in self.pending.items():note(w.list,k+"   →   "+pretty(v))
    def browse(self,query=""):
        d,l=dlg(self.w,"Caelestia settings",850,680)
        search=QLineEdit();search.setPlaceholderText("Find a field, type or category");search.setText(query)
        row=line(l);row.addWidget(search)
        filt=QComboBox();filt.addItems(["All","Favourites","Overridden","Pending","Inherited"]);row.addWidget(filt)
        grid=tree(l,["Configuration path","Type","Value"]);grid.setColumnWidth(1,140);grid.setColumnWidth(2,170)
        hint=note(l,"Inherited values use the shell default. Double-click to edit.")
        def draw():
            selected=grid.currentItem().data(0,256) if grid.currentItem() else ""
            grid.clear();j=self.raw();diff=self.w.diff();idx=filt.currentIndex()
            for k,t in SCHEMA.items():
                if not all(v in (k+" "+t).lower() for v in search.text().lower().split()):continue
                x=get(j,k);pending=k in self.pending or "j."+k in diff
                if pending:x=self.at(k)
                if not [True,k in self.favourites,x is not UNSET,pending,x is UNSET][idx]:continue
                item=QTreeWidgetItem([("★  " if k in self.favourites else "")+k,t,("• " if pending else "")+pretty(x)])
                item.setData(0,256,k);grid.addTopLevelItem(item)
                if pending:item.setForeground(2,QColor("#a3e6c1"))
                if k==selected:grid.setCurrentItem(item)
            if grid.currentItem() is None and grid.topLevelItemCount():grid.setCurrentItem(grid.topLevelItem(0))
            hint.setText(f"{grid.topLevelItemCount()} settings   ·   Inherited uses the shell default. Double-click to edit.")
        def act(what):
            if not grid.currentItem():return
            k=grid.currentItem().data(0,256)
            if what=="edit":self.editor(d,k)
            elif what=="star":
                self.favourites.symmetric_difference_update({k});self.o.atomic(self.state/"favourites.json",dump(sorted(self.favourites)))
            elif what=="reset":
                if self.w.ask("Remove this override and inherit the shell default for "+k+"?"):self.set(k,UNSET)
            else:
                self.pending.pop(k,None)
                if "j."+k in self.w.orig:self.w.current["j."+k]=self.w.orig["j."+k]
            draw()
        row=line(l)
        for title,what in [("Edit","edit"),("★ Favourite","star"),("Use default","reset"),("Undo edit","undo")]:
            self.button(row,title,lambda x=what:act(x))
        self.button(row,"Done",d.accept,True)
        grid.itemDoubleClicked.connect(self.guard(lambda:act("edit")))
        search.textChanged.connect(draw);filt.currentIndexChanged.connect(draw);draw();d.exec();self.w.rebuild()
    def editor(self,parent,k):
        t=SCHEMA[k];x=self.at(k)
        d,l=dlg(parent,k,630,400 if t.endswith("List") or t=="QVariantMap" else 230)
        note(l,t+"   ·   "+("No explicit override" if x is UNSET else "Configured locally"))
        if t=="bool":
            ctrl=QComboBox();ctrl.addItems(["Off","On"]);ctrl.setCurrentIndex(int(x is True));l.addWidget(ctrl);value=lambda:bool(ctrl.currentIndex())
        elif t in ("double","int"):value=number(l,k,x,t)
        elif t=="Enum":
            ctrl=QComboBox();ctrl.addItems(ENUM[k])
            ctrl.setCurrentIndex(next((i for i,v in enumerate(ENUM[k]) if v.lower()==str(x).lower()),0))
            l.addWidget(ctrl);value=ctrl.currentText
        elif t=="QString":
            ctrl=QLineEdit("" if x is UNSET else str(x));l.addWidget(ctrl);value=ctrl.text
            if k.endswith(".family"):
                fonts=QFontComboBox();fonts.currentFontChanged.connect(lambda font:ctrl.setText(font.family()));l.addWidget(fonts)
            if k.startswith("paths."):
                self.button(l,"Choose folder" if k.endswith("Dir") else "Choose image",lambda:ctrl.setText((QFileDialog.getExistingDirectory(d) if k.endswith("Dir") else QFileDialog.getOpenFileName(d)[0]) or ctrl.text()))
        elif t=="EntryList":
            note(l,"Drag rows to reorder. Tick an item to enable it. Use the component’s native ID.")
            ctrl=QListWidget();ctrl.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove);l.addWidget(ctrl)
            def add(entry):
                if not entry.get("id"):return
                item=QListWidgetItem(entry["id"]);item.setData(256,entry);item.setCheckState(Qt.CheckState.Checked if entry.get("enabled",True) else Qt.CheckState.Unchecked);ctrl.addItem(item)
            defaults={"bar.statusIcons":"network bluetooth lockStatus audio microphone battery","utilities.quickToggles":"wifi bluetooth mic settings gameMode dnd vpn"}
            for a in ([{"id":v} for v in defaults.get(k,"").split()] if x is UNSET else x):add(a)
            row=line(l);self.button(row,"Add ID",lambda:add({"id":QInputDialog.getText(d,"Add","Component ID")[0].strip()}))
            self.button(row,"Remove selected",lambda:ctrl.takeItem(ctrl.currentRow()))
            def value():
                return [ctrl.item(i).data(256)|{"enabled":ctrl.item(i).checkState()==Qt.CheckState.Checked} for i in range(ctrl.count())]
        else:
            note(l,"Edit JSON. Only enter commands you trust. Array order is preserved.")
            ctrl=QPlainTextEdit(pretty_json(x if x is not UNSET else {} if t=="QVariantMap" else []));l.addWidget(ctrl)
            value=lambda:parse(ctrl.toPlainText())
            if t in TEMPLATES or t=="QStringList":
                self.button(l,"Append example",lambda:ctrl.setPlainText(pretty_json(value()+[TEMPLATES.get(t,"")])))
        def submit():
            new=value();valid(k,new)
            if k.startswith(("session.commands","launcher.actions","general.apps.","utilities.vpn","lock.","general.idle","launcher.enableDangerousActions")) or k=="enabled":
                if not self.w.ask("This can affect commands, availability or lock behaviour. Have you reviewed "+k+"?"):return
            self.set(k,new);d.accept()
        l.addStretch();row=line(l);self.button(row,"Cancel",d.reject);self.button(row,"Stage change",submit,True);d.exec()

    def preview(self):
        after=self.prepare()
        if after==self.w.raw: return view(self.w,"Review changes","No edits are pending.")
        view(self.w,"Review changes",changes_text(self.w.raw,after),True)
    def trial(self):
        w=self.w
        allowed=("appearance.","background.","bar.","border.","dashboard.","osd.")
        fail_if(self.rules is not None or self.tabs is not None or any(not k.startswith("j.") or not k[2:].startswith(allowed) for k in w.diff()) or
                any(not k.startswith(allowed) for k in self.pending),"Trial is limited to native visual, bar, background, dashboard and OSD edits. Apply or discard other changes first.")
        after=self.prepare()
        fail_if(after==w.raw,"Stage a visual change first.")
        self.o.commit(w.raw,after)
        confirm=QMessageBox(w);confirm.setWindowTitle("Temporary settings");confirm.setText("Keep these changes? Reverting in 15 seconds.")
        confirm.setStandardButtons(QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No)
        confirm.setDefaultButton(QMessageBox.StandardButton.No)
        timer=QTimer(confirm);start=time.monotonic()
        def tick():
            left=15-int(time.monotonic()-start)
            if left<=0:confirm.reject()
            else:confirm.setText(f"Keep these changes? Reverting in {left} seconds.")
        timer.timeout.connect(tick);timer.start(200)
        try:keep=confirm.exec()==QMessageBox.StandardButton.Yes
        finally:timer.stop()
        if not keep:self.o.commit(after,w.raw)
        w.reload(True)
    def snapshots(self):
        w=self.w;o=self.o
        d,l=dlg(w,"Restore points")
        grid=tree(l,["Name","Time","Files"])
        def refresh():
            grid.clear()
            for p in sorted((o.STATE/"history").glob("*"),reverse=True):
                if p.is_symlink() or not p.is_dir():continue
                title=(p/"title").read_text() if (p/"title").is_file() else "Restore point"
                item=QTreeWidgetItem([("★ " if (p/"pin").exists() else "")+title,p.name[:19].replace(".",":"),str(sum((p/x).is_file() for x in w.raw))])
                item.setData(0,256,str(p));grid.addTopLevelItem(item)
            if grid.topLevelItemCount():grid.setCurrentItem(grid.topLevelItem(0))
        def action(which):
            if which=="new":w.backup();refresh();return
            if not grid.currentItem():return
            p=Path(grid.currentItem().data(0,256));pin=p/"pin"
            if which=="name":
                n,ok=QInputDialog.getText(d,"Name","Restore point name")
                if ok:o.atomic(p/"title",n.strip()[:80])
            elif which=="pin":
                if pin.exists():pin.unlink()
                else:o.atomic(pin,"1")
            elif which=="delete":
                fail_if(pin.exists(),"Unpin before deleting.")
                if w.ask("Delete only the selected restore point?"):shutil.rmtree(p)
            elif which=="compare":view(d,"Current → saved",changes_text(w.raw,o.restore_data(p,w.raw)))
            elif which=="restore":d.accept();w.restore(p)
            elif which=="file":
                fail_if(self.count() or w.diff(),"Finish pending edits first.")
                saved=o.restore_data(p,w.raw)
                keys=[key for key in w.raw if w.raw[key]!=saved[key]]
                fail_if(not keys,"No differences.")
                table=o.FILES|o.MODULES|{"mirror":"Phone preferences"}
                names=[table[k] for k in keys]
                name,ok=QInputDialog.getItem(d,"Restore one file","File",names,0,False)
                if ok and w.ask("Restore "+name+" and back up the current version?"):
                    k=keys[names.index(name)];out=w.raw|{k:saved[k]};o.values(out);o.commit(w.raw,out);d.accept();w.reload(True)
            refresh()
        refresh()
        for pairs in [[("Create","new"),("Rename","name"),("Pin / unpin","pin"),("Delete","delete")],[("Compare","compare"),("Restore file","file"),("Restore all","restore")]]:
            row=line(l)
            for name,act in pairs:self.button(row,name,lambda a=act:action(a))
        d.exec()
    def export_profile(self):
        data=parse(self.prepare()["j"])
        profile={k:get(data,k) for k in SCHEMA if safe_key(k) and get(data,k) is not UNSET}
        name=QFileDialog.getSaveFileName(self.w,"Export portable shell preferences","orbit-profile.json","JSON (*.json)")[0]
        if name:self.o.atomic(Path(name),pretty_json({"orbit":1,"settings":profile})+"\n")
    def import_profile(self):
        name=QFileDialog.getOpenFileName(self.w,"Import portable shell preferences","","JSON (*.json)")[0]
        if not name:return
        fail_if(Path(name).stat().st_size>256000,"Profile is too large.")
        data=parse(Path(name).read_text())
        fail_if(data.get("orbit")!=1,"Expected a profile exported by Orbit Studio.")
        changes=data["settings"]
        for k,x in changes.items():
            fail_if(not safe_key(k),"Unsupported or private field "+k);valid(k,x)
        for k,x in changes.items():self.set(k,x)
        self.w.rebuild();self.preview()
    def diagnostics(self):
        w=self.w;o=self.o
        lines=["Orbit Studio · local compatibility report", "Shell-only" if w.shell_only else "Lua + shell",
               f"{len(o.fields)} registered controls, {len(w.current)} detected",f"{len(SCHEMA)} shell paths (Caelestia 2.5 metadata)",
               f"Python {sys.version.split()[0]} · {sys.platform}",""]
        for app in "caelestia qs Hyprland hyprctl ffmpeg ffprobe mpv gtk-launch brightnessctl tlpctl wpctl pactl nmcli bluetoothctl scrcpy adb".split():
            lines.append(("✓ " if shutil.which(app) else "– ")+app)
        for k,path in (o.FILES|o.MODULES).items():
            p=o.CFG/path
            lines.append(f"{path} · "+("missing" if not p.exists() else "symlink" if p.is_symlink() else "writable" if os.access(p,os.W_OK) else "read-only"))
        lines.append("Live bindings · "+("available" if o.live_bindings()!=None else "unavailable"))
        view(w,"Compatibility", "\n".join(lines),True)
    def cheat(self):
        o=self.o;w=self.w
        rows=[(o.key_label(key),label) for _,key,label in o.assigned(w.current)]
        rows.extend((o.key_label(key),label) for _,label,key in o.current_fixed(w.raw,w.current))
        rows.extend((key,area+" / "+title) for area,key,title in o.local_shortcuts())
        text="\n".join(f"{key:34}   {title}" for key,title in sorted(rows))
        view(w,"Shortcut sheet",text,True)
    def import_keys(self):
        o=self.o;w=self.w
        d,l=dlg(w,"Portable bindings",640,335)
        note(l,"Export enabled desktop actions, installed application IDs and workspace bindings. Commands, files, URLs and disabled rows stay local. Review app names before sharing.")
        def work(save):
            rows=w.current[o.CUSTOM]
            allowed={"app","workspace","move","silent","action"}
            if save:
                path=QFileDialog.getSaveFileName(d,"Save","orbit-shortcuts.json")[0]
                if path:o.atomic(Path(path),pretty_json([r for r in rows if r["kind"] in allowed and r["enabled"]]))
            else:
                path=QFileDialog.getOpenFileName(d,"Import","","JSON (*.json)")[0]
                if not path:return
                fail_if(Path(path).stat().st_size>256000,"File too large.")
                incoming=parse(Path(path).read_text());apps=o.shortcut_apps()
                for r in incoming:
                    fail_if(set(r)!={"key","kind","name","target","trigger","enabled"} or r["kind"] not in allowed or r["enabled"] is not True or r["trigger"] not in o.TRIGGERS,"Unsupported binding")
                    fail_if(r["kind"]=="app" and r["target"] not in apps,"App unavailable")
                    o.chord(r["key"]);o.shortcut_dispatch(r)
                out=rows+[r for r in incoming if r not in rows]
                o.shortcut_lua(out);o.check_shortcuts(w.raw,w.diff()|{o.CUSTOM:out},w.current|{o.CUSTOM:out})
                w.current[o.CUSTOM]=out;d.accept();w.select("Shortcuts")
        self.button(l,"Export",lambda:work(True));self.button(l,"Import and stage",lambda:work(False))
        d.exec()
    def access(self):
        d,l=dlg(self.w,"Accessibility",580,420)
        note(l,"Stage a group of related settings. Fine-tune them on the original pages before Apply.")
        def group(data):
            for k,v in data.items():
                if k in self.w.current:self.w.current[k]=v
            d.accept();self.w.rebuild()
        for name,opts in [
            ("Large type and pointer",{"j.appearance.font.scale":1.25,"cursorSize":32,"cursor.hide_on_key_press":False,"cursor.inactive_timeout":0}),
            ("Reduced motion",{"animations.enabled":False,"j.background.visualiser.enabled":False,"live.enabled":False}),
            ("Higher contrast",{"j.appearance.transparency.enabled":False,"windowOpacity":1,"blurEnabled":False,"tint.contrast":0.5}),
            ("Lock-screen privacy",{"j.lock.hideNotifs":True,"j.notifs.openExpanded":False})]:
            self.button(l,name,lambda a=opts:group(a))
        self.button(l,"Right-to-left preview · Now",lambda:self.w.setLayoutDirection(Qt.LayoutDirection.RightToLeft if self.w.isLeftToRight() else Qt.LayoutDirection.LeftToRight))
        d.exec()
    def colours(self):
        d,l=dlg(self.w,"Contrast & accent",570,360)
        sample=note(l,"");hexes=["#c4b3ff","#15151e"]
        def refresh():
            a,b=sorted(map(luminance,hexes));ratio=(b+.05)/(a+.05)
            sample.setStyleSheet(f"color:{hexes[0]};background:{hexes[1]};border-radius:18px;padding:24px;font-size:18px")
            sample.setText("Orbit Settings    "+hexes[0]+" on "+hexes[1]+f"    {ratio:.2f}∶1")
        def pick(i):
            c=QColorDialog.getColor(QColor(hexes[i]),d)
            if c.isValid():hexes[i]=c.name();refresh()
        refresh();row=line(l);self.button(row,"Text",lambda:pick(0));self.button(row,"Background",lambda:pick(1))
        if "tint.fallback" in self.w.current:
            def stage():
                self.w.current["tint.fallback"]=hexes[0];d.accept();self.w.select("Wallpaper colours")
            self.button(l,"Stage as fallback colour",stage)
        self.button(l,"Open typography",lambda:self.browse("appearance.font."))
        d.exec()
    def wallpapers(self):
        d,l=dlg(self.w,"Wallpaper collection",760,610)
        base=get(self.raw(),"paths.wallpaperDir")
        directory=Path(base).expanduser() if isinstance(base,str) else self.o.HOME/"Pictures/Wallpapers"
        p=self.state/"wallpapers.json"
        saved=self.o.num(p.read_text(),{}) if p.exists() else {}
        star=set(saved.get("star",[]))
        directory=Path(saved.get("folder",str(directory)))
        pics=QListWidget();pics.setViewMode(QListView.ViewMode.IconMode);pics.setResizeMode(QListView.ResizeMode.Adjust)
        from PyQt6.QtCore import QSize
        pics.setIconSize(QSize(165,100));pics.setGridSize(QSize(185,144));l.addWidget(pics)
        def refresh():
            pics.clear()
            if not directory.is_dir():return
            from PyQt6.QtGui import QImageReader
            for f in sorted(directory.iterdir(),key=lambda x:(str(x) not in star,x.name.lower())):
                if f.suffix.lower() not in (".jpg",".webp",".png",".jpeg",".avif") or not f.is_file():continue
                rd=QImageReader(str(f));rd.setScaledSize(rd.size().scaled(165,100,Qt.AspectRatioMode.KeepAspectRatio))
                item=QListWidgetItem(QIcon(QPixmap.fromImage(rd.read())),("★ " if str(f) in star else "")+f.name[:18])
                item.setData(256,str(f));pics.addItem(item)
                if pics.count()>=250:break
        def save():
            self.o.atomic(p,dump({"folder":str(directory),"star":sorted(star)}));refresh()
        def choose():
            nonlocal directory
            folder=QFileDialog.getExistingDirectory(d,"Wallpaper folder",str(directory))
            if folder:directory=Path(folder);save()
        def selected():
            fail_if(not pics.currentItem(),"Choose an image first.");return pics.currentItem().data(256)
        def toggle():star.symmetric_difference_update({selected()});save()
        def apply():
            path=selected()
            self.w.action("caelestia","wallpaper","-f",path);d.accept()
        row=line(l);self.button(row,"Folder",choose);self.button(row,"★ Favourite",toggle)
        self.button(row,"Set wallpaper · Now",apply,True)
        if "Live wallpaper" in self.w.nav:self.button(row,"Video",lambda:(d.accept(),self.w.select("Live wallpaper")))
        refresh();d.exec()

    def widgets(self):
        d,l=dlg(self.w,"Desktop widgets",790,640)
        note(l,"Desktop Widget Control · These actions run immediately. Template positions are in 56 px grid cells.")
        layout=tree(l,["Widget","Size","Position","Template"])
        info=note(l,"")
        template=parse((ROOT/"presets/widget-layout.json").read_text())["widgets"]
        targets={w["type"]:w for w in template}
        def ipc(*args):return run("qs","ipc","-c","desktop-widget-control","call","desktopWidgets",*map(str,args))
        def refresh():
            obj=parse(ipc('list'));layout.clear()
            for w in obj["widgets"]:
                ref=targets.get(w["type"])
                t=f'{ref["size"]} · {ref["x"]}, {ref["y"]}' if ref else "—"
                it=QTreeWidgetItem([w["id"],w["size"],f'{w["x"]}, {w["y"]}',t])
                it.setData(0,256,w);layout.addTopLevelItem(it)
            info.setText(f"{layout.topLevelItemCount()} widgets · "+obj.get("theme",""))
        def act(action):
            if action=="add":
                names=ipc("modules").splitlines()
                name,ok=QInputDialog.getItem(d,"Local catalogue","Installed widget",names,0,False)
                if not ok:return
                result=ipc("add",name,"")
            elif action in ("edit","done","pause","resume","toggleVisible"):
                result=ipc(action)
            else:
                fail_if(not layout.currentItem(),"Select a widget.")
                w=layout.currentItem().data(0,256);ident=w["id"]
                if action=="template":
                    ref=targets.get(w["type"]);fail_if(not ref,"No matching template.")
                    fail_if(w.get("locked"),"Unlock this widget first.")
                    if not self.w.ask(f'Move {ident} to {ref["x"]}, {ref["y"]} and use size {ref["size"]}?'):return
                    result=ipc("move",ident,ref["x"],ref["y"])
                    if result=="ok" and w["size"]!=ref["size"]:
                        result=ipc("size",ident,ref["size"])
                        if result!="ok":ipc("move",ident,w["x"],w["y"])
                elif action in ("style","set"):
                    opts=w["st" if action=="style" else "cfg"]
                    keys=[k for k in opts if k.lower() not in ("user","claudeapi","shortcut","login","token","key","command","password","apikey")]
                    k,ok=QInputDialog.getItem(d,"Option","Setting",keys,0,False)
                    if not ok:return
                    txt,ok=QInputDialog.getText(d,"Value","JSON value",text=dump(opts[k]))
                    if not ok:return
                    v=parse(txt);fail_if(type(v)!=type(opts[k]),"Keep the same value type.")
                    result=ipc(action,ident,k,dump(v))
                elif action=="remove":
                    if not self.w.ask("Remove "+ident+" and its options?"):return
                    result=ipc(action,ident)
                elif action=="duplicate":
                    result=ipc("add",w["type"],w["size"])
                elif action=="center":result=ipc("center",ident,"both")
                else:
                    ipc("edit");result=ipc("select",ident)
            refresh();info.setText(result or "Sent to widget host")
        for actions in [[("Open grid","edit"),("Select","select"),("Centre","center"),("Finish","done")],
                        [("Catalogue","add"),("Add same type","duplicate"),("Use preset position","template"),("Remove","remove")],
                        [("Style","style"),("Options","set"),("Pause","pause"),("Resume","resume"),("Show / hide","toggleVisible")]]:
            row=line(l)
            for title,action in actions:self.button(row,title,lambda a=action:act(a))
        self.button(l,"Refresh list",refresh)
        try:refresh()
        except Exception:info.setText("Start Desktop Widget Control to use the live editor.")
        d.exec()
    def battery(self):
        d,l=dlg(self.w,"Power monitor",640,415)
        big=note(l,"");big.setStyleSheet("font-size:29px;font-weight:bold")
        graph=QLabel();l.addWidget(graph);small=note(l,"")
        readings=[]; timer=QTimer(d)
        def update():
            try:
                bat=next(Path("/sys/class/power_supply").glob("BAT*"))
                b=dict(i.partition("=")[::2] for i in (bat/"uevent").read_text().splitlines())
                def val(k):return float(b.get("POWER_SUPPLY_"+k,0))
                status=b.get("POWER_SUPPLY_STATUS","Unknown")
                watts=abs(val("POWER_NOW")/1e6 or val("CURRENT_NOW")*val("VOLTAGE_NOW")/1e12)
                actual=val("ENERGY_FULL") or val("CHARGE_FULL")
                design=val("ENERGY_FULL_DESIGN") or val("CHARGE_FULL_DESIGN")
                power=f"{watts:.2f} W" if watts else "Power unavailable"
                big.setText(f'{val("CAPACITY"):g}%  ·  {power}  ·  {status}')
                if watts:readings.append(watts)
                del readings[:-90]
                health=f"{100*actual/design:.1f}%" if actual and design else "Unknown"
                avg=f"{sum(readings)/len(readings):.2f} W" if readings else "Unavailable"
                small.setText(f"Battery flow · Mean {avg} · Health estimate {health} · Samples every 4 seconds while open. Charging power is not system drain.")
                pix=QPixmap(570,130);pix.fill(QColor("#20232c"))
                painter=QPainter(pix);painter.setPen(QPen(QColor("#9ce9c6"),4))
                for i,x in enumerate(readings):painter.drawLine(7+i*6,125,7+i*6,125-round(120*x/max(1,max(readings))))
                painter.end();graph.setPixmap(pix)
            except (ValueError,StopIteration,OSError):big.setText("No compatible battery detected");timer.stop()
        timer.timeout.connect(update);timer.start(4000);update()
        self.button(l,"Reset measurement",lambda:(readings.clear(),update()));d.exec();timer.stop();d.deleteLater()
    def system(self):
        d,l=dlg(self.w,"Audio & network",640,510)
        note(l,"System controls open in their own installed editor. Orbit never changes CPU policy here.")
        for title,args in [("Per-app mixer and routing",["pavucontrol"]),("Bluetooth",["blueman-manager"] if shutil.which("blueman-manager") else ["gnome-control-center","bluetooth"]),
                           ("Wi-Fi",["gnome-control-center","wifi"]),("Network and VPN",["nm-connection-editor"] if shutil.which("nm-connection-editor") else ["gnome-control-center","network"])]:
            self.button(l,title,lambda a=args:self.w.action(*a)).setEnabled(bool(shutil.which(args[0])))
        self.button(l,"Volume limit and steps",lambda:self.browse("services."))
        self.button(l,"VPN providers",lambda:self.browse("utilities.vpn"))
        self.button(l,"Show active audio devices",lambda:view(d,"Audio devices",run("wpctl","status")))
        self.button(l,"Network device status",lambda:view(d,"Network devices",run("nmcli","-f","DEVICE,TYPE,STATE","device","status")))
        d.exec()
    def phones(self):
        d,l=dlg(self.w,"Phone & screen mirror",740,590)
        helper=self.o.CFG/"quickshell/caelestia/modules/dashboard/orbit_phone.py"
        paired=QComboBox();l.addWidget(paired)
        info=note(l,"Select a paired phone. Available actions depend on its plugins.")
        buttons={}
        def loaded():
            dev=paired.currentData() or {};acts=dev.get("actions",[])
            for k,b in buttons.items():
                actual={"share":"shareFile","compose":"shareText","browse":"mount"}.get(k,k)
                b.setEnabled(dev.get("online",False) and (actual in acts or (k=="browse" and dev.get("mounted"))))
            if dev:info.setText(("Connected" if dev["online"] else "Offline")+" · "+str(dev.get("level",-1))+"%")
        def refresh():
            fail_if(not helper.is_file(),"Install the Orbit dashboard phone integration to use GSConnect actions.")
            res=parse(run(sys.executable,str(helper),"status",timeout=8));paired.clear()
            for phone in res["phones"]:paired.addItem(phone["name"],phone)
            if not paired.count():info.setText(res["status"])
            loaded()
        def invoke(key):
            dev=paired.currentData()
            if dev and dev["online"]:self.w.action(sys.executable,str(helper),"do",key,dev["path"])
        for section in [[("Ping","ping"),("Ring","ring"),("Messages","sms"),("Files","share"),("Send text","compose")],
                        [("Browse","browse"),("Unmount","unmount"),("Push clipboard","clipboardPush"),("Pull clipboard","clipboardPull"),("Mute ring","muteCall")]]:
            row=line(l)
            for title,key in section:buttons[key]=self.button(row,title,lambda k=key:invoke(k))
        paired.currentIndexChanged.connect(loaded)
        row=line(l);self.button(row,"Refresh",refresh);self.button(row,"GSConnect",lambda:self.w.action("gapplication","action","org.gnome.Shell.Extensions.GSConnect","preferences"))
        note(l,"scrcpy · Select an already authorised USB or TCP device separately. This list is independent of the GSConnect device above.")
        devices=QComboBox();l.addWidget(devices)
        def discover():
            devices.clear()
            for entry in run("adb","devices","-l").splitlines():
                a=entry.split()
                if len(a)>=2 and a[1]=="device" and re.fullmatch(r"[\w.:-]+",a[0]):
                    devices.addItem(next((i[6:] for i in a if i.startswith("model:")),a[0])+" · "+("TCP" if ":" in a[0] else "USB"),a[0])
        audio=QCheckBox("Forward audio");l.addWidget(audio)
        quality=QComboBox();quality.addItems(["Native","1280 px","960 px"]);l.addWidget(quality)
        def mirror(action):
            dev=devices.currentData();fail_if(not dev,"Choose an authorised device first.")
            if action=="usb":
                if self.w.ask("Switch the selected debugging connection back to USB?"):self.w.action("adb","-s",dev,"usb")
                return
            args=["scrcpy","-s",dev]
            if not audio.isChecked():args.append("--no-audio")
            if quality.currentIndex():args.extend(["--max-size",quality.currentText().split()[0]])
            fail_if(not QProcess.startDetached(args[0],args[1:]),"Could not start scrcpy.")
        row=line(l);self.button(row,"List authorised devices",discover);self.button(row,"Mirror",lambda:mirror("start"));self.button(row,"TCP off",lambda:mirror("usb"))
        note(l,"For initial hotspot setup, use the existing Phone tab on the dashboard.")
        try:refresh()
        except Exception:loaded();info.setText("GSConnect helper unavailable. Mirroring is independent.")
        d.exec()
    def display(self):
        d,l=dlg(self.w,"Displays",670,460)
        monitors=parse(run("hyprctl","-j","monitors"))
        sel=QComboBox();l.addWidget(sel)
        for m in monitors:sel.addItem(m["name"]+" · "+m.get("description",""),m)
        modes=QComboBox();l.addWidget(modes)
        scale=QDoubleSpinBox();scale.setRange(.5,4);scale.setSingleStep(.05);scale.setPrefix("Scale  ");l.addWidget(scale)
        x=QSpinBox();y=QSpinBox();row=line(l)
        for spin,p in [(x,"X  "),(y,"Y  ")]:spin.setRange(-32000,32000);spin.setPrefix(p);row.addWidget(spin)
        rot=QComboBox();rot.addItems(["normal","90","180","270","flipped","flipped-90","flipped-180","flipped-270"]);l.addWidget(rot)
        def change():
            m=sel.currentData();modes.clear();modes.addItems(m["availableModes"])
            i=next((i for i,t in enumerate(m["availableModes"]) if t.startswith(f'{m["width"]}x{m["height"]}@') and abs(float(t.split("@")[1].rstrip("Hz"))-m["refreshRate"])<.4),-1)
            modes.setCurrentIndex(i);scale.setValue(m["scale"]);x.setValue(m["x"]);y.setValue(m["y"]);rot.setCurrentIndex(m["transform"])
        sel.currentIndexChanged.connect(self.guard(change));change()
        def args():
            fail_if(not modes.currentText(),"The active mode is not in this display's list.")
            return ["wlr-randr","--output",sel.currentData()["name"],"--mode",modes.currentText(),"--scale",str(scale.value()),"--pos",f"{x.value()},{y.value()}","--transform",rot.currentText()]
        def test():
            new=args();change();old=args();run(*new)
            q=QMessageBox(d);q.setText("Keep this display configuration? Reverting after 15 seconds.");q.setStandardButtons(QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No);q.setDefaultButton(QMessageBox.StandardButton.No)
            QTimer.singleShot(15000,q.reject)
            if q.exec()!=QMessageBox.StandardButton.Yes:run(*old)
            d.accept()
        note(l,"Session only. The compositor must support wlr-randr. The confirmation dialog must stay running.")
        self.button(l,"Test for 15 seconds",test);d.exec()
    def screen_time(self):
        import screen_time
        screen_time.show(self)

    def workspace_motion(self):
        import workspace_motion
        workspace_motion.show(self)

    def modules(self):
        d,l=dlg(self.w,"Integrations",690,550)
        note(l,"Installer checks are read-only. Changes can restart the shell. Save and close other editors first.")
        def launch(flag,check):
            fail_if(self.count() or self.w.diff(),"Save pending changes first.")
            cmd=[sys.executable,str(ROOT/"orbit.py"),flag]
            if check:
                view(d,"Check result",run(*cmd,"--check",timeout=35));return
            if self.w.ask("Run "+flag+" now? Review the module guide and back up your setup first."):
                self.w.action(*cmd);d.accept()
        for label,flag in [("Live wallpaper","dynamic"),("Wallpaper colours","colours"),("Material overview","material-overview")]:
            note(l,label);row=line(l)
            for a,f,c in [("Check","--"+flag,True),("Install","--"+flag,False),("Undo","--undo-"+flag,False)]:
                self.button(row,a,lambda f=f,c=c:launch(f,c))
        self.button(l,"Open local module guide",lambda:QDesktopServices.openUrl(QUrl.fromLocalFile(str(ROOT/"docs/MODULES.md"))))
        self.button(l,"Show installed versions",lambda:view(d,"Installed versions",versions()))
        d.exec()

    def memory(self):
        p=self.o.HOME/".local/state/orbit-window-memory/windows.json"
        db=parse(p.read_text())
        d,l=dlg(self.w,"Window memory")
        note(l,"Saved layouts on this computer. Use Windows to adjust restoration behaviour.")
        table=tree(l,["Application","Saved state"])
        for k,v in sorted(db["apps"].items()):
            item=QTreeWidgetItem([k,dump(v)]);item.setToolTip(1,pretty_json(v));table.addTopLevelItem(item)
        table.setColumnWidth(1,320)
        self.button(l,"Inspect selected",lambda:view(d,"Window record",table.currentItem().toolTip(1)) if table.currentItem() else None)
        d.exec()
    def gestures(self):
        d,l=dlg(self.w,"Gesture rehearsal",650,400)
        note(l,"Choose a finger count and drag in the test area. System-reserved gestures may never reach an app. This preview does not capture global input.")
        fingers=QComboBox();fingers.addItems(["3 fingers","4 fingers"]);l.addWidget(fingers)
        class Pad(QLabel):
            def mousePressEvent(p,e):p.start=e.position()
            def mouseReleaseEvent(p,e):
                delta=e.position()-getattr(p,"start",e.position())
                if delta.manhattanLength()<30:return
                direction="horizontal" if abs(delta.x())>abs(delta.y()) else "up" if delta.y()<0 else "down"
                k="gesture"+fingers.currentText()[0]+direction
                p.setText(fingers.currentText()+" · "+direction+"  →  "+self.w.current.get(k,"Unassigned"))
        pad=Pad("Drag here");pad.setAlignment(Qt.AlignmentFlag.AlignCenter);pad.setStyleSheet("background:#30294b;border-radius:22px;font-size:18px");l.addWidget(pad,1)
        self.button(l,"Edit gestures",lambda:(d.accept(),self.w.select("Gestures")));d.exec()
    def rules_editor(self,section):
        original=read_rules(self.w.raw["u"])[1]
        data=json.loads(dump(original if self.rules is None else self.rules))
        title,example=EXAMPLES[section]
        d,l=dlg(self.w,title,770,600)
        note(l,"Only Orbit Studio rules appear here. Plain JSON, one object per entry. Review generated Lua before applying. Later rules can override earlier dotfiles.")
        grid=tree(l,["Rule","Details"])
        def draw():
            grid.clear()
            for i,rule in enumerate(data.get(section,[])):
                it=QTreeWidgetItem([str(rule.get("class",rule.get("name",rule.get("workspace",rule.get("leaf",i+1))))),dump(rule)])
                it.setData(0,256,i);it.setToolTip(1,dump(rule));grid.addTopLevelItem(it)
            grid.setColumnWidth(1,450)
        def edit(index=None):
            new=index is None
            obj=example.copy() if new else data[section][index].copy()
            ed,form=dlg(d,title,520,480)
            vals={}
            if section in ("windows","devices"):
                def pick():
                    if section=="windows":
                        keys=sorted({x["class"] for x in parse(run("hyprctl","-j","clients")) if x.get("class")})
                    else:
                        dev=parse(run("hyprctl","-j","devices"))
                        keys=sorted({x["name"] for k in ("mice","keyboards") for x in dev.get(k,[])})
                    fail_if(not keys,"Nothing detected.")
                    text,ok=QInputDialog.getItem(ed,"Choose","Active item",keys,0,False)
                    if ok:vals["class" if section=="windows" else "name"][1](text)
                self.button(form,"Choose running app" if section=="windows" else "Choose detected device",pick)
            body=QFormLayout();form.addLayout(body)
            for key,default in example.items():
                value=obj.get(key,default);options=CHOICES.get((section,key))
                if options:
                    b=QComboBox();b.addItems(options);b.setCurrentText(value);vals[key]=(b.currentText,b.setCurrentText)
                elif type(value)==bool:
                    b=QCheckBox();b.setChecked(value);vals[key]=(b.isChecked,b.setChecked)
                elif type(value) in (int,float):
                    b=QSpinBox() if type(value)==int else QDoubleSpinBox()
                    lo,hi=RANGES.get(key,(0,9999));b.setRange(lo,hi)
                    if type(value)==float:b.setSingleStep(.05)
                    b.setValue(value);vals[key]=(b.value,b.setValue)
                else:
                    b=QLineEdit(value);vals[key]=(b.text,b.setText)
                body.addRow(key.replace("_"," ").capitalize(),b)
            note(form,HELP[section])
            def accept():
                r={k:a() for k,(a,b) in vals.items()};rule_line(section,r,len(data.get(section,[])))
                if new:data.setdefault(section,[]).append(r)
                else:data[section][index]=r
                ed.accept();draw()
            self.button(form,"Keep rule",accept,True);ed.exec()
        def modify(action):
            fail_if(not grid.currentItem(),"Select an entry.")
            i=grid.currentItem().data(0,256)
            if action=="edit":edit(i)
            else:data[section].pop(i);draw()
        def stage():
            cleaned={k:v for k,v in data.items() if v}
            write_rules(self.w.raw["u"],cleaned)
            self.rules=cleaned if cleaned!=original else None
            d.accept();self.w.rebuild()
        draw();row=line(l)
        self.button(row,"Add",edit);self.button(row,"Edit",lambda:modify("edit"));self.button(row,"Remove",lambda:modify("remove"))
        self.button(row,"Preview Lua",lambda:view(d,"Generated Lua",rules_block(data)))
        self.button(row,"Stage",stage,True);d.exec()

    def tab_editor(self):
        raw=self.w.raw.get("tabs","")
        names=[m[1] for m in self.o.phone_tabs(raw)]
        fail_if(len(names)<2,"This dashboard does not have a compatible tab list.")
        d,l=dlg(self.w,"Dashboard order",535,500)
        note(l,"Drag the tabs to reorder them, including hidden tabs. Use Dashboard for individual card switches.")
        box=QListWidget();box.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        for name in self.tabs or names:
            item=QListWidgetItem(name.replace("Component","").replace("dash","dashboard").title())
            item.setData(256,name);box.addItem(item)
        l.addWidget(box)
        def stage():
            ordered=[box.item(i).data(256) for i in range(box.count())]
            self.tabs=None if ordered==names else ordered
            if "phonePosition" in self.w.current:self.w.current["phonePosition"]=ordered.index("phoneComponent")+1
            d.accept();self.w.rebuild()
        self.button(l,"Stage order",stage,True);d.exec()
    def clip(self):
        d,l=dlg(self.w,"Wallpaper clip",615,480)
        note(l,"Create a silent local copy with a shorter loop, lower frame rate or a centre crop. The original is never overwritten.")
        path=QLineEdit(self.w.current.get("live.video",""));l.addWidget(path)
        self.button(l,"Choose local video",lambda:path.setText(QFileDialog.getOpenFileName(d,"Video","","Video (*.mp4 *.mov *.mkv *.webm *.m4v)")[0] or path.text()))
        form=QFormLayout();l.addLayout(form)
        start=QDoubleSpinBox();start.setRange(0,86400);start.setSuffix(" s")
        length=QDoubleSpinBox();length.setRange(.5,300);length.setValue(8);length.setSuffix(" s")
        fps=QSpinBox();fps.setRange(8,60);fps.setValue(24)
        crop=QComboBox();crop.addItems(["Original","16:10","16:9","4:3","1:1"])
        for title,item in [("Start",start),("Duration",length),("Frames per second",fps),("Crop",crop)]:form.addRow(title,item)
        msg=note(l,"Encoding requires ffmpeg with libx264.")
        def parameters():
            source,seconds=self.o.live_video(path.text())
            a,b=start.value(),length.value()
            fail_if(a+b>seconds+.01,f"Clip exceeds {seconds:.2f} seconds.")
            vf=[]
            if crop.currentIndex():
                ratio=crop.currentText().replace(":","/")
                vf.append(f"crop='trunc(min(iw,ih*{ratio})/2)*2':'trunc(min(ih,iw/({ratio}))/2)*2'")
            vf+=[f"fps={fps.value()}","scale='min(1920,iw)':-2"]
            return source,a,b,",".join(vf)
        def preview():
            source,a,b,vf=parameters()
            fail_if(not QProcess.startDetached("mpv",["--no-config","--no-audio","--no-sub",f"--start={a}",f"--length={b}","--",str(source)]),"Install mpv for preview.")
        def save():
            source,a,b,vf=parameters()
            name=QFileDialog.getSaveFileName(d,"Export MP4",str(self.o.HOME/"Pictures/Orbit-clip.mp4"),"Video (*.mp4)")[0]
            if not name:return
            dest=Path(name)
            fail_if(dest.exists(),"Choose a new file name.")
            p=QProcess(d);p.setProgram("ffmpeg")
            p.setArguments(["-nostdin","-v","error","-n","-protocol_whitelist","file","-ss",str(a),"-i",str(source),"-t",str(b),"-map","0:V:0","-map_metadata","-1","-an","-sn","-dn","-vf",vf,"-c:v","libx264","-pix_fmt","yuv420p","-threads","2",str(dest)])
            progress=QProgressDialog("Exporting wallpaper…","Cancel",0,0,d)
            progress.setMinimumDuration(0);progress.setAutoClose(False)
            p.finished.connect(lambda *_:progress.accept())
            p.start();fail_if(not p.waitForStarted(3000),"Could not start ffmpeg.")
            if p.state()!=QProcess.ProcessState.NotRunning:progress.exec()
            if p.state()!=QProcess.ProcessState.NotRunning:
                p.kill();p.waitForFinished();msg.setText("Cancelled. Check the output folder for a partial file.");return
            fail_if(p.exitCode()!=0,bytes(p.readAllStandardError()).decode(errors="replace")[-400:] or "Encoding failed")
            msg.setText("Exported "+dest.name)
            if "live.video" in self.w.current and self.w.ask("Stage this clip as the live wallpaper?"):
                self.w.current["live.video"]=str(dest);d.accept();self.w.select("Live wallpaper")
        self.button(l,"Preview time range",preview);self.button(l,"Export silent copy",save,True);d.exec()
    def routines(self):
        d,l=dlg(self.w,"Automatic profiles",670,480)
        note(l,"Optional while Orbit is running. Select exported shell profiles or still wallpapers for each condition. A change applies immediately with a snapshot. Pending edits pause automation. Processor settings are never changed.")
        file=self.state/"routine.json"
        data=self.o.num(file.read_text(),{}) if file.exists() else {}
        mode=QComboBox();mode.addItems(["Paused","Battery / plugged in","Day / night (07:00–19:00)","Internal / external display"]);mode.setCurrentIndex(data.get("mode",0));l.addWidget(mode)
        form=QFormLayout();l.addLayout(form);boxes={}
        for i,title in enumerate(("First condition","Second condition")):
            for key,kind in [("profile","Profile"),("image","Wallpaper")]:
                name=key+str(i);txt=QLineEdit(data.get(name,""));row=QHBoxLayout();row.addWidget(txt);boxes[name]=txt
                self.button(row,"Choose",lambda t=txt,k=key:t.setText(QFileDialog.getOpenFileName(d,"Choose","","Profile (*.json)" if k=="profile" else "Images (*.png *.jpg *.jpeg *.webp)")[0] or t.text()))
                form.addRow(title+" · "+kind,row)
        note(l,getattr(self,"routine_status","Select Paused to stop. A condition with no file leaves the current settings unchanged."))
        def save():
            conf={k:t.text().strip() for k,t in boxes.items()}|{"mode":mode.currentIndex()}
            for k,v in conf.items():
                if not v or k=="mode":continue
                fail_if(not Path(v).is_file(),"Choose an existing local file.")
                if k.startswith("profile"):profile_settings(Path(v))
            if conf["mode"] and not self.w.ask("Apply the selected files automatically while Orbit runs?"):return
            self.o.atomic(file,pretty_json(conf));self.start_routine();d.accept()
        self.button(l,"Save schedule",save,True);d.exec()
    def start_routine(self):
        if hasattr(self,"timer"):self.timer.stop()
        file=self.state/"routine.json"
        if not file.is_file():return
        data=self.o.num(file.read_text(),{})
        if type(data)!=dict or data.get("mode") not in (1,2,3):return
        self.timer=QTimer(self.w);self.timer.setInterval(60000);self.last=None
        def tick():
            if self.w.dirty() or QApplication.activeModalWidget():return
            try:
                mode=data["mode"]
                if mode==1:
                    sources=[p for p in Path("/sys/class/power_supply").glob("*/online") if (p.parent/"type").read_text().strip()=="Mains"]
                    fail_if(not sources,"No AC adapter found.")
                    which=any(p.read_text().strip()=="1" for p in sources)
                elif mode==2:which=not (7<=time.localtime().tm_hour<19)
                else:which=any(not s.name().startswith(("eDP","LVDS")) for s in QApplication.screens())
                if self.last==which:return
                name=data["profile"+str(int(which))];wall=data["image"+str(int(which))]
                if name:
                    settings=profile_settings(Path(name));out=self.raw()
                    for k,v in settings.items():put(out,k,v)
                    if out!=self.raw():
                        after=self.w.raw|{"j":pretty_json(out)+"\n"}
                        self.o.commit(self.w.raw,after);self.w.reload(True)
                if wall and Path(wall).is_file():self.w.action("caelestia","wallpaper","-f",wall)
                self.last=which;self.routine_status="Schedule active"
            except Exception as e:
                self.timer.stop();self.routine_status="Schedule paused · "+str(e);self.w.note.setText("Check automatic profiles")
        self.timer.timeout.connect(tick);self.timer.start()
    def profile_editor(self):
        d,l=dlg(self.w,"Saved profiles",680,490)
        root=self.state/"profiles"
        root.mkdir(parents=True,exist_ok=True)
        files=QListWidget();l.addWidget(files)
        def refresh():
            files.clear();files.addItems(sorted(p.stem for p in root.glob("*.json") if not p.is_symlink()))
        def action(kind):
            if kind!="Save draft":
                fail_if(not files.currentItem(),"Select a saved profile.")
                src=root/(files.currentItem().text()+".json")
            if kind in ("Save draft","Clone","Rename"):
                name,ok=QInputDialog.getText(d,"Profile","Name")
                if not ok:return
                fail_if(not re.fullmatch(r"[\w -]{1,64}",name.strip()),"Use letters, numbers, spaces or hyphens.")
                target=root/(name.strip()+".json");fail_if(target.exists(),"Name in use.")
                if kind=="Save draft":
                    j=parse(self.prepare()["j"]);settings={k:get(j,k) for k in SCHEMA if safe_key(k) and get(j,k) is not UNSET}
                    self.o.atomic(target,pretty_json({"orbit":1,"settings":settings}))
                elif kind=="Clone":self.o.atomic(target,src.read_text())
                else:src.rename(target)
            elif kind=="Delete":
                if self.w.ask("Delete this saved profile?"):src.unlink()
            else:
                for k,v in profile_settings(src).items():self.set(k,v)
                d.accept();self.w.rebuild();self.preview()
            refresh()
        note(l,"Profiles keep explicit non-sensitive numeric, boolean and enum shell overrides. Save draft includes unapplied edits.")
        row=line(l)
        for title in ("Save draft","Clone","Rename","Delete","Stage"):self.button(row,title,lambda a=title:action(a))
        refresh();d.exec()


def profile_settings(path):
    fail_if(path.stat().st_size>256000,"Profile too large.")
    d=parse(path.read_text())
    fail_if(d.get("orbit")!=1 or not isinstance(d.get("settings"),dict),"Expected an Orbit profile.")
    for k,v in d["settings"].items():
        fail_if(not safe_key(k),"Profile contains a nonportable setting.")
        valid(k,v)
    return d["settings"]

EXAMPLES={
 "windows":("Per-app rules",{"class":"","float":True,"center":True,"width":900,"height":650,"opacity":1.0,"workspace":0}),
 "workspaces":("Workspace rules",{"workspace":"1","monitor":"","persistent":False,"gaps_in":3,"gaps_out":5,"layout":"scrolling"}),
 "devices":("Pointer device",{"name":"","sensitivity":0.0,"accel_profile":"adaptive","natural_scroll":False,"left_handed":False,"scroll_factor":1.0}),
 "animations":("Animation curves",{"leaf":"windowsIn","enabled":True,"speed":3.0,"x1":0.2,"y1":0.0,"x2":0.1,"y2":1.0}),
 "input":("Keyboard & mouse",{"kb_layout":"us","kb_variant":"","kb_options":"","repeat_rate":35,"repeat_delay":250,"follow_mouse":1})}
CHOICES={("devices","accel_profile"):["adaptive","flat"],("workspaces","layout"):["scrolling","dwindle","master"],
         ("animations","leaf"):["windowsIn","windowsOut","windowsMove","workspaces","fade","layersIn","layersOut","specialWorkspace"]}
RANGES={"sensitivity":(-1,1),"scroll_factor":(.1,6),"opacity":(.1,1),"width":(100,8192),"height":(100,8192),"speed":(.1,40),
        "x1":(0,1),"x2":(0,1),"y1":(-2,3),"y2":(-2,3),"follow_mouse":(0,3),"repeat_rate":(1,120),"repeat_delay":(100,2000)}
HELP={"windows":"Use an exact class. Width and height apply to floating windows. Workspace 0 leaves the workspace unchanged.",
      "workspaces":"Use a workspace number, name:… or special:… selector. An empty monitor follows the compositor.",
      "devices":"Check the device name. Use a mouse or a touchpad. A matching rule may override an existing device configuration.",
      "animations":"The four coordinates define a cubic Bézier easing curve. Custom swipe handlers may temporarily override it.",
      "input":"Examples include us,in for layouts and grp:alt_shift_toggle for options. Confirm you can type your login password in the selected layout."}

def rule_line(section,r,i):
    template=EXAMPLES[section][1]
    fail_if(set(r)!=set(template),"Unexpected rule fields")
    for k,default in template.items():
        x=r[k]
        if type(default) in (int,float):
            lo,hi=RANGES.get(k,(0,9999))
            fail_if(type(x) not in (int,float) or (type(default)==int and type(x)!=int) or not lo<=x<=hi,"Out of range "+k)
        elif type(default)==str:
            fail_if(not isinstance(x,str) or not re.fullmatch(r"[\w.,: +@/-]{0,150}",x),"Unsupported name or option in "+k)
        else:fail_if(type(x)!=bool,"Expected boolean "+k)
        if (section,k) in CHOICES:fail_if(x not in CHOICES[section,k],"Unknown "+k)
    def args(data):return "{"+", ".join(k+" = "+dump(v) for k,v in data.items())+"}"
    if section=="devices":
        fail_if(not r['name'],"Missing device name")
        return "hl.device("+args(r)+")"
    if section=="input":
        fail_if(not r["kb_layout"].strip(),"Enter at least one keyboard layout.")
        return "hl.config({input="+args(r)+"})"
    if section=="windows":
        fail_if(not r["class"].strip(),"Missing application class")
        p={"float":r["float"],"opacity":str(r["opacity"])+" override"}
        if r["float"]:p.update(center=r["center"],size=f'{r["width"]} {r["height"]}')
        if r["workspace"]:p["workspace"]=str(r["workspace"])
        pattern="^"+re.escape(r["class"]).replace("\\ "," ").replace("\\-","-")+"$"
        return "hl.window_rule({match={class="+dump(pattern)+"}, "+args(p)[1:]+")"
    if section=="workspaces":
        fail_if(not r["workspace"].strip(),"Missing workspace")
        return "hl.workspace_rule("+args({k:v for k,v in r.items() if v!=""})+")"
    name="orbitStudio"+str(i)
    points="{{%s,%s},{%s,%s}}"%(r["x1"],r["y1"],r["x2"],r["y2"])
    return 'hl.curve("'+name+'",{type="bezier",points='+points+'})\nhl.animation('+args({k:r[k] for k in ("leaf","enabled","speed")}|{"bezier":name})+')'

START="-- Orbit Studio rules v1 "
END="-- End Orbit Studio rules"
def rules_block(data):
    lines=[START+dump(data)]
    for section,group in data.items():
        for i,r in enumerate(group):lines.append(rule_line(section,r,i))
    return "\n".join([*lines,END])+"\n"
def read_rules(text):
    if START not in text and END not in text:return text,{}
    fail_if(text.count(START)!=1 or text.count(END)!=1,"Ambiguous Studio markers")
    start=text.index(START);data=parse(text[start+len(START):].splitlines()[0])
    block=rules_block(data)
    fail_if(text[start:]!=block,"The Studio rules were edited or moved. Preserve them as the last block in hypr-user.lua.")
    return text[:start],data
def write_rules(text,data):
    base,_=read_rules(text)
    return base+("" if base.endswith("\n") or not base else "\n")+rules_block(data) if data else base

def changes_text(raw,after):
    return "\n".join("".join(difflib.unified_diff(raw[k].splitlines(True),after[k].splitlines(True),fromfile=k+" (before)",tofile=k+" (after)",n=1)) for k in raw if raw[k]!=after[k]) or "No differences"

def luminance(col):
    c=QColor(col)
    values=[x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in (c.redF(),c.greenF(),c.blueF())]
    return sum(x*y for x,y in zip(values,[.2126,.7152,.0722]))
