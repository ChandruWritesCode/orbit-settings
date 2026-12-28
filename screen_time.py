#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Opt-in Screen Time for a writable Caelestia dashboard."""
import subprocess,sys
import argparse, hashlib, json, os, tempfile
from pathlib import Path
from orbit_platform import qt_tool

SERVICE = r'''pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.services

Singleton {
    id: meter
    property bool ready: false
    property bool failed: false
    property var days: ({})
    property double since: 0
    property string previous: ""
    property int revision: 0
    property bool dirty: false
    readonly property string current: ShellState.orbitSecure || OrbitLive.off || OrbitLive.asleep || idle.isIdle
        ? "" : "@" + (Hypr.activeToplevel?.lastIpcObject?.class || Hypr.activeToplevel?.wayland?.appId || "")
    IdleMonitor { id: idle; timeout: 300; respectInhibitors: true }
    FileView {
        id: history
        path: Quickshell.env("HOME") + "/.local/state/orbit-screen-time/usage.json"
        atomicWrites: true
        blockLoading: true
        onSaveFailed: { meter.failed=true; meter.dirty=true }
        onSaved: meter.failed=false
    }
    Component.onCompleted: {
        try {
            const db=JSON.parse(history.text())
            if (!db || typeof db!=="object" || Array.isArray(db)) throw Error("Invalid history")
            for (const k of Object.keys(db)) {
                const d=db[k]
                if (!Array.isArray(d.hours) || d.hours.length!==24 || !d.apps) throw Error("Invalid day")
            }
            days=db
            since=Date.now()
            previous=current
            ready=true
            revision++
        } catch(e) { failed=true; console.warn("Screen time:",e) }
    }
    Component.onDestruction: if (ready) { history.blockWrites=true; tick(true) }
    onCurrentChanged: if (ready) tick(!current)
    Timer { interval: 30000; repeat: true; running: meter.ready && !!meter.current; onTriggered: meter.tick(true) }

    function key(d) { return Qt.formatDate(d,"yyyy-MM-dd") }
    function dateBack(n) {
        const d=new Date()
        return new Date(d.getFullYear(),d.getMonth(),d.getDate()-n,12)
    }
    function record(start,end,app) {
        if (!app || end-start>90000) return
        while (start<end) {
            const d=new Date(start), k=key(d)
            const stop=Math.min(end,start+3600000-d.getMinutes()*60000-d.getSeconds()*1000-d.getMilliseconds())
            const day=days[k] || (days[k]={hours:Array(24).fill(0),apps:{}})
            day.hours[d.getHours()]+=stop-start
            day.apps[app]=(day.apps[app]||0)+stop-start
            start=stop
            dirty=true
        }
    }
    function tick(save) {
        const now=Date.now()
        record(since,now,previous)
        since=now
        previous=current
        if (save && dirty) {
            const oldest=key(dateBack(6))
            for (const k of Object.keys(days)) if (k<oldest) delete days[k]
            dirty=false
            history.setText(JSON.stringify(days))
        }
        revision++
    }
    function duration(ms) {
        const m=Math.floor(ms/60000)
        return m>=60 ? Math.floor(m/60)+"h "+(m%60)+"m" : m ? m+"m" : ms>0 ? "<1m" : "0m"
    }
    function report(period) {
        const serial=revision
        const week=period===2, bars=[], apps={}
        let total=0, peak=0
        for (let n=week?6:period;n>=(week?0:period);n--) {
            const d=dateBack(n), day=days[key(d)]
            let sum=0
            for (let i=0;i<24;i++) {
                const v=day?.hours[i] || 0
                sum+=v
                if (!week) bars.push({v:v,label:i%4===0?String(i):"",detail:("0"+i).slice(-2)+":00"})
            }
            if (week) bars.push({v:sum,label:Qt.formatDate(d,"ddd"),detail:Qt.formatDate(d,"ddd d MMM")})
            total+=sum
            if (day) for (const a of Object.keys(day.apps)) apps[a]=(apps[a]||0)+day.apps[a]
        }
        for (const b of bars) peak=Math.max(peak,b.v)
        const list=Object.keys(apps).map(a=>({app:a.slice(1),ms:apps[a]})).sort((a,b)=>b.ms-a.ms)
        return {bars:bars,total:total,peak:peak,list:list,date:dateBack(period)}
    }
    readonly property string today: failed ? "Unavailable" : duration(report(0).total)
}
'''
PAGE = r'''pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Widgets
import Caelestia.Config
import qs.services
import qs.components
import qs.utils

RowLayout {
    id: page
    spacing: 12
    property int period: 0
    property int selected: -1
    onPeriodChanged: { selected=-1; usage.positionViewAtBeginning() }
    readonly property var dataSet: OrbitScreenTime.report(period)
    readonly property color accent: Colours.palette.m3primary
    readonly property color subtle: Colours.palette.m3onSurfaceVariant
    readonly property color surface: Qt.tint(Colours.tPalette.m3surfaceContainer,Qt.alpha(accent,.065))
    readonly property string caption: period===2 ? "Last 7 days  ·  including today" :
        Qt.formatDate(dataSet.date,"dddd, d MMMM")
    component Label: StyledText { font.pixelSize: 14; color: page.subtle }
    Rectangle {
        Layout.fillHeight: true
        Layout.fillWidth: true
        radius: Tokens.rounding.extraLarge
        color: page.surface
        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 22
            spacing: 10
            RowLayout {
                Layout.fillWidth: true
                spacing: 5
                Repeater {
                    model: ["Today","Yesterday","Last 7 days"]
                    delegate: Rectangle {
                        id: opt
                        required property int index
                        required property string modelData
                        readonly property bool chosen: page.period===index
                        Layout.fillWidth: true
                        Layout.preferredWidth: 1
                        implicitHeight: 40
                        radius: chosen ? 22 : 13
                        color: chosen ? page.accent : Qt.alpha(page.accent,over.hovered ? .19 : .09)
                        Behavior on color { ColorAnimation { duration: 170 } }
                        Label {
                            anchors.centerIn: parent
                            text: opt.modelData
                            font.weight: Font.DemiBold
                            color: opt.chosen ? Colours.palette.m3onPrimary : Colours.palette.m3onSurface
                        }
                        HoverHandler { id: over; cursorShape: Qt.PointingHandCursor }
                        TapHandler { onTapped: page.period=opt.index }
                    }
                }
            }
            Label { text: page.caption; Layout.topMargin: 6 }
            RowLayout {
                StyledText {
                    text: OrbitScreenTime.duration(page.dataSet.total)
                    color: page.accent
                    font.pixelSize: 39
                    font.weight: Font.DemiBold
                    Layout.fillWidth: true
                }
                Label {
                    readonly property var bin: page.dataSet.bars[page.selected]
                    text: bin ? bin.detail+"  ·  "+OrbitScreenTime.duration(bin.v) :
                        (page.period===2 ? "Daily peak" : "Hourly peak")+"  ·  "+OrbitScreenTime.duration(page.dataSet.peak)
                }
            }
            Item {
                Layout.fillWidth: true
                Layout.fillHeight: true
                Repeater {
                    model: 3
                    delegate: Rectangle {
                        required property int index
                        width: parent.width
                        height: 1
                        y: (parent.height-28)*index/2
                        color: Qt.alpha(page.subtle,.16)
                    }
                }
                Row {
                    id: chart
                    anchors.fill: parent
                    Repeater {
                        model: page.dataSet.bars.length
                        delegate: Item {
                            id: col
                            required property int index
                            readonly property var bin: page.dataSet.bars[index]
                            width: chart.width/page.dataSet.bars.length
                            height: chart.height
                            Rectangle {
                                anchors.horizontalCenter: parent.horizontalCenter
                                anchors.bottom: parent.bottom
                                anchors.bottomMargin: 28
                                width: parent.width*.68
                                radius: width/2
                                color: page.selected===col.index ? Colours.palette.m3tertiary : page.accent
                                height: col.bin?.v ? Math.max(4,(parent.height-28)*col.bin.v/Math.max(1,page.dataSet.peak)) : 0
                                Behavior on height { NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }
                            }
                            Label {
                                anchors.horizontalCenter: parent.horizontalCenter
                                anchors.bottom: parent.bottom
                                text: col.bin?.label ?? ""
                                font.pixelSize: 12
                            }
                            HoverHandler {
                                onHoveredChanged: {
                                    if (hovered) page.selected=col.index
                                    else if (page.selected===col.index) page.selected=-1
                                }
                            }
                            TapHandler { onTapped: page.selected=col.index }
                        }
                    }
                }
                Label {
                    anchors.centerIn: parent
                    visible: !page.dataSet.total
                    text: "No screen time recorded"
                }
            }
            Label {
                font.pixelSize: 13
                text: OrbitScreenTime.failed ? "Couldn’t read or save local history" :
                    "Active, unlocked time  ·  Pauses after 5 minutes idle"
            }
        }
    }
    Rectangle {
        Layout.preferredWidth: 398
        Layout.fillHeight: true
        radius: Tokens.rounding.extraLarge
        color: page.surface
        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 22
            spacing: 12
            RowLayout {
                MaterialIcon { text: "apps"; color: page.accent }
                StyledText { text: "App usage"; font.pixelSize: 20; font.weight: Font.DemiBold }
                Item { Layout.fillWidth: true }
                Label { text: "In focus" }
            }
            ListView {
                id: usage
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                model: page.dataSet.list.length
                Label { anchors.centerIn: parent; visible: !usage.count; text: "No app activity yet" }
                delegate: RowLayout {
                    id: row
                    required property int index
                    readonly property var entry: page.dataSet.list[index]
                    readonly property string app: entry?.app ?? ""
                    readonly property var desktop: app ? DesktopEntries.heuristicLookup(app) : null
                    width: usage.width
                    height: 58
                    spacing: 12
                    IconImage {
                        implicitSize: 30
                        source: row.app ? Icons.getAppIcon(row.app,"application-x-executable") : Quickshell.iconPath("user-desktop")
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 7
                        RowLayout {
                            StyledText {
                                Layout.fillWidth: true
                                text: row.desktop?.name || row.app || "Desktop"
                                elide: Text.ElideRight
                                font.pixelSize: 15
                            }
                            Label { text: OrbitScreenTime.duration(row.entry?.ms || 0) }
                        }
                        Rectangle {
                            Layout.fillWidth: true
                            implicitHeight: 7
                            radius: 4
                            color: Qt.alpha(page.accent,.13)
                            Rectangle {
                                height: parent.height
                                width: parent.width*(row.entry?.ms || 0)/Math.max(1,page.dataSet.total)
                                radius: 4
                                color: page.accent
                            }
                        }
                    }
                }
            }
        }
    }
}
'''
FOOTER = '''                    implicitHeight: cards.implicitHeight + 74 + (phoneRow.visible ? 74 : 0)
                    Rectangle {
                        id: screenChip
                        anchors.bottom: parent.bottom
                        width: parent.width
                        height: 64
                        radius: Tokens.rounding.extraLarge
                        readonly property color accent: Colours.palette.m3primary
                        readonly property var stats: OrbitScreenTime.report(0)
                        readonly property var topApp: stats.list.find(item=>item.app.length>0)
                        readonly property var entry: topApp ? DesktopEntries.heuristicLookup(topApp.app) : null
                        color: Qt.tint(Colours.tPalette.m3surfaceContainer,Qt.alpha(accent,hover.hovered ? .18 : .095))
                        border.color: Qt.alpha(accent,.16)
                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 18
                            anchors.rightMargin: 14
                            spacing: 14
                            MaterialIcon { text:"timelapse"; color:screenChip.accent; fontStyle:Tokens.font.icon.medium }
                            Column {
                                StyledText { text:"Screen time today"; font.pixelSize:13; color:Colours.palette.m3onSurfaceVariant }
                                StyledText { text:OrbitScreenTime.today; font.weight:Font.DemiBold; font.pixelSize:19 }
                            }
                            Column {
                                visible: screenChip.width>=680
                                StyledText { text:"Yesterday"; font.pixelSize:13; color:Colours.palette.m3onSurfaceVariant }
                                StyledText {
                                    readonly property real elapsed: OrbitScreenTime.report(1).total
                                    text:elapsed ? OrbitScreenTime.duration(elapsed) : "—"
                                    font.weight: Font.DemiBold
                                    font.pixelSize:17
                                }
                            }
                            Item {
                                Layout.fillWidth:true
                                Layout.preferredHeight:38
                                Layout.leftMargin:6
                                Layout.rightMargin:6
                                Row {
                                    id: miniPlot
                                    anchors.fill:parent
                                    spacing:3
                                    Repeater {
                                        model:24
                                        delegate: Rectangle {
                                            required property int index
                                            readonly property real amount:screenChip.stats.bars[index].v
                                            anchors.bottom:parent.bottom
                                            width:Math.max(1,(miniPlot.width-69)/24)
                                            height:amount ? Math.max(6,miniPlot.height*amount/Math.max(1,screenChip.stats.peak)) : 3
                                            radius:width/2
                                            color:amount ? screenChip.accent : Qt.alpha(screenChip.accent,.24)
                                        }
                                    }
                                }
                            }
                            ColumnLayout {
                                visible: screenChip.width>=620
                                Layout.preferredWidth:Math.min(212,screenChip.width*.25)
                                Layout.maximumWidth:Math.min(212,screenChip.width*.25)
                                spacing:2
                                StyledText { text:"Most used"; font.pixelSize:13; color:Colours.palette.m3onSurfaceVariant }
                                RowLayout {
                                    Layout.fillWidth:true
                                    StyledText {
                                        Layout.fillWidth:true
                                        Layout.minimumWidth:0
                                        text:screenChip.entry?.name || screenChip.topApp?.app || "—"
                                        font.weight:Font.DemiBold
                                        font.pixelSize:15
                                        elide:Text.ElideRight
                                    }
                                    StyledText {
                                        text:screenChip.topApp ? OrbitScreenTime.duration(screenChip.topApp.ms) : ""
                                        color:screenChip.accent
                                        font.pixelSize:14
                                    }
                                }
                            }
                            MaterialIcon { text:"chevron_right"; color:screenChip.accent }
                        }
                        HoverHandler { id:hover; cursorShape:Qt.PointingHandCursor }
                        TapHandler { onTapped: root.screenState.dashboardTab=root.dashboardTabs.findIndex(t=>t.component===timeComponent) }
                    }
                    PhoneStrip {
                        id: phoneRow
                        width: parent.width
                        anchors.bottom: parent.bottom
                        anchors.bottomMargin: 74
'''
BASE=Path.home()/".config/quickshell/caelestia"
STATE=Path.home()/".local/state/orbit-screen-time"
D="modules/dashboard/"
FILES=["shell.qml",D+"Content.qml","services/OrbitScreenTime.qml",D+"ScreenTimePage.qml"]
def replace(src,old,new):
    if src.count(old)!=1: raise SystemExit("Unexpected shell version near "+old[:50])
    return src.replace(old,new)
def build(old):
    shell,content,svc,page=old
    if not shell or not content:
        raise ValueError("Screen Time requires a user-local Caelestia shell and dashboard.")
    service=SERVICE
    if "property: \"orbitSecure\"" not in shell or not (BASE/"services/OrbitLive.qml").exists():
        service=service.replace("ShellState.orbitSecure || OrbitLive.off || OrbitLive.asleep", "locked")
        service=service.replace("id: meter","id: meter\n    property bool locked: true")
        shell=replace(shell,"    settings.watchFiles: false",
            '    Binding { target: OrbitScreenTime; property: "locked"; value: lock.lock.secure }\n    settings.watchFiles: false')
    if "import qs.services" not in content:
        content=replace(content,"import qs.components\n","import qs.components\nimport qs.services\n")
    if svc is not None or page is not None or "timeComponent" in content:
        raise SystemExit("Existing screen time files found. No changes made.")
    anchor="    settings.watchFiles: false"
    shell=replace(shell,anchor,anchor+"\n    readonly property var screenTimeTracker: OrbitScreenTime")
    anchor="        return allTabs.filter(tab => tab.enabled);"
    content=replace(content,anchor,'''        allTabs.push({component:timeComponent,iconName:"timelapse",text:"Screen time",enabled:true})
'''+anchor)
    anchor="            Component {\n                id: dashComponent"
    content=replace(content,anchor,"            Component { id: timeComponent; Item { implicitWidth: 1040; implicitHeight: 388; ScreenTimePage { anchors.fill: parent } } }\n\n"+anchor)
    if "id: phoneRow" not in content:
        chip=FOOTER.split("                    PhoneStrip {")[0].replace(" + (phoneRow.visible ? 74 : 0)", "")
        original="                Dash {\n                    screenState: root.screenState\n                    facePicker: root.facePicker\n                }"
        content=replace(content,original,"                Item {\n                    implicitWidth: Math.max(760,cards.implicitWidth)\n"+chip+
            "                    Dash { id: cards; anchors.horizontalCenter: parent.horizontalCenter; screenState: root.screenState; facePicker: root.facePicker }\n                }")
    else:
        content=replace(content,'''                    implicitHeight: cards.implicitHeight + (phoneRow.visible ? phoneRow.implicitHeight + 10 : 0)
                    PhoneStrip {
                        id: phoneRow
                        width: parent.width
                        anchors.bottom: parent.bottom
''',FOOTER)
    return [shell,content,service,PAGE]

def put(path,value):
    if value is None:
        path.unlink(missing_ok=True)
        return
    with tempfile.NamedTemporaryFile("w",dir=path.parent,delete=False) as f:
        f.write(value)
    os.replace(f.name,path)
def digest(x):
    return hashlib.sha256(x.encode()).hexdigest() if x is not None else None
def export_history(dest):
    history=json.loads((STATE/"usage.json").read_text())
    with open(dest,"x",encoding="utf-8",opener=lambda path,flags:os.open(path,flags,0o600)) as f:
        json.dump(history,f,indent=2)

def verify(new):
    with tempfile.TemporaryDirectory() as temp:
        for path,source in zip(FILES,new):
            if source is None: continue
            q=Path(temp)/Path(path).name
            q.write_text(source)
            subprocess.run([qt_tool("qmlcachegen"),"-o",str(q)+"c",str(q)],check=True)

def main():
    p=argparse.ArgumentParser()
    group=p.add_mutually_exclusive_group()
    group.add_argument("--undo",action="store_true")
    group.add_argument("--check",action="store_true")
    group.add_argument("--export",metavar="NEW_FILE")
    args=p.parse_args()
    if os.getuid()==0: raise SystemExit("Run as your desktop user.")
    if args.export: return export_history(args.export)
    paths=[BASE/f for f in FILES]
    if any(f.is_symlink() for f in paths): raise SystemExit("Refusing to replace a symlink")
    old=[f.read_text() if f.exists() else None for f in paths]
    backup=STATE/"backup.json"
    upgrade=backup.exists()
    if upgrade:
        manifest=json.loads(backup.read_text())
        if list(map(digest,old))!=manifest["after"]:
            raise SystemExit("Shell files changed since installation. Kept all edits. Backup in "+str(backup))
        new=manifest["before"] if args.undo else build(manifest["before"])
        verify(new)
        if new==old or args.check:
            print("Already updated." if new==old else "Compatible upgrade. No changes made.")
            return
    elif args.undo:
        raise SystemExit("No installation to undo.")
    else:
        new=build(old)
        verify(new)
        if args.check:
            print("Compatible. No changes made.")
            return
        STATE.mkdir(parents=True,exist_ok=True,mode=0o700)
        if not (STATE/"usage.json").exists(): put(STATE/"usage.json","{}")
        put(backup,json.dumps(dict(before=old,after=list(map(digest,new)))))
    if old!=[f.read_text() if f.exists() else None for f in paths]:
        if not upgrade: backup.unlink()
        raise ValueError("Dashboard changed during validation. Retry.")
    changed=[]
    try:
        for i in [2,3,1,0] if not args.undo else [0,1,3,2]:
            if old[i]==new[i]: continue
            put(paths[i],new[i])
            changed.append(i)
        if upgrade and not args.undo:
            manifest["after"]=list(map(digest,new))
            put(backup,json.dumps(manifest))
    except BaseException:
        for i in reversed(changed): put(paths[i],old[i])
        if not upgrade: backup.unlink()
        raise
    if args.undo: backup.unlink()
    print("Removed. Usage history retained." if args.undo else "Screen time installed. Reload Caelestia.")
if __name__=="__main__": main()

def show(studio):
    from PyQt6.QtWidgets import QDialog, QVBoxLayout, QLabel, QFileDialog, QMessageBox
    w=studio.w
    if w.dirty(): raise ValueError("Apply or discard pending changes first.")
    dialog=QDialog(w)
    dialog.setWindowTitle("Screen time")
    layout=QVBoxLayout(dialog)
    note=QLabel("Optional dashboard tab and summary. Tracks focused app IDs and hourly totals locally for seven days. Pauses on lock and after five minutes idle. Removing the module keeps its history.")
    note.setWordWrap(True)
    layout.addWidget(note)
    dialog.setMinimumWidth(440)
    def run(*flags):
        result=subprocess.run([sys.executable,str(Path(__file__).resolve()),*flags],
                              timeout=30,capture_output=True,text=True)
        if result.returncode: raise ValueError((result.stderr or result.stdout)[-900:])
        QMessageBox.information(dialog,"Screen time",result.stdout.strip())
        if "--check" not in flags and "Already updated" not in result.stdout:
            dialog.accept()
            w.reload(True)
            w.reload_shell()
    def export():
        name,_=QFileDialog.getSaveFileName(dialog,"Export private usage history to a new file","orbit-usage.json","JSON (*.json)")
        if name:
            export_history(name)
            QMessageBox.information(dialog,"Screen time","Saved local usage history.")
    studio.button(layout,"Check compatibility",lambda:run("--check"))
    studio.button(layout,"Install or update dashboard tracking",run,True)
    if (STATE/"usage.json").exists(): studio.button(layout,"Export usage history",export)
    if (STATE/"backup.json").exists(): studio.button(layout,"Remove dashboard tracking",lambda:run("--undo"))
    dialog.exec()
