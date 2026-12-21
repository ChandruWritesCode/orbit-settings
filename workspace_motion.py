# SPDX-License-Identifier: GPL-3.0-only
"""Icon layouts for Orbit's Material workspace overview."""
import os
import re
import subprocess
import tempfile
from pathlib import Path

STYLES = (
    ("Material rows", "One row per workspace. Icons rise in sequence."),
    ("Magnifying dock", "Point at an icon to lift it and gently enlarge its neighbours."),
    ("Workspace groups", "Compact grids with an animated workspace indicator."),
    ("Radial switcher", "Icons fan out around each workspace number."),
    ("Radial dock", "A ring with dock magnification. Point at a window to lift it outwards."),
)
MARK = "readonly property int orbitMotion: "
VIEW = r"""
                Item {
                    id: rows
                    readonly property int orbitMotion: 5
                    readonly property bool radial: orbitMotion >= 4
                    readonly property bool across: orbitMotion >= 3
                    readonly property bool dock: orbitMotion === 2 || orbitMotion === 5
                    readonly property real span: across ? Math.min(view.width, radial ? Math.min(view.height,Math.max(360,view.width/Math.min(3,Math.max(1,body.count)))) : Math.min(440,view.width)) : view.width
                    readonly property real rise: across ? view.height : Math.min(body.rowHeight, dock ? 178 : 142)
                    readonly property real pitch: (across ? span : rise)+18
                    readonly property real extent: Math.max(0,body.count*pitch-18)
                    readonly property real room: across ? view.width : view.height
                    readonly property real offset: extent<=room ? (room-extent)/2 : Math.max(room-extent,Math.min(0,(room-pitch+18)/2-body.selected*pitch))
                    width: across ? extent : view.width
                    height: across ? view.height : extent
                    x: across ? offset : 0
                    y: across ? 0 : offset
                    Behavior on x { Glide {} }
                    Behavior on y { Glide {} }

                    function iconFor(name, alt) {
                        const aliases = {"zen":"app.zen_browser.zen","zen-browser":"app.zen_browser.zen",
                            "code":"com.visualstudio.code","obsidian":"md.obsidian.Obsidian",
                            "ptyxis":"org.gnome.Ptyxis","nautilus":"org.gnome.Nautilus"}
                        const ready = DesktopEntries.applications.values.length > 0
                        for (const key of [name,alt,aliases[String(name).toLowerCase()]]) {
                            if (!key) continue
                            const icon = (ready && DesktopEntries.heuristicLookup(key)?.icon) || key
                            if (icon.startsWith("/")) return "file://"+icon
                            if (icon.startsWith("file:")) return icon
                            const path = Quickshell.iconPath(icon,true)
                            if (path) return path
                        }
                        return ""
                    }
                    Repeater {
                        id: lanes
                        model: root.spaces
                        delegate: Item {
                            id: lane
                            required property int index
                            required property var modelData
                            readonly property var clients: Array.from(modelData?.toplevels.values ?? []).filter(c=>c).sort((a,b)=>(a.lastIpcObject?.at?.[0] ?? 0)-(b.lastIpcObject?.at?.[0] ?? 0))
                            readonly property int n: clients.length
                            property int positionIndex: -1
                            readonly property int cursor: positionIndex<0 ? Math.max(0,clients.findIndex(c=>c.activated)) : Math.max(0,Math.min(n-1,positionIndex))
                            readonly property bool selected: body.selected===index
                            readonly property bool receiving: body.dragging && body.destinationIndex===index && body.origin!==index
                            property int hoverIndex: -1
                            readonly property int focusIndex: hoverIndex>=0 ? hoverIndex : selected ? cursor : -1
                            function shift(d) {
                                body.choice=index
                                hoverIndex=-1
                                positionIndex=Math.max(0,Math.min(n-1,cursor+d))
                            }
                            width: rows.span; height: rows.rise
                            x: rows.across ? index*rows.pitch : 0
                            y: rows.across ? 0 : index*rows.pitch
                            visible: x+rows.x+width>0 && y+rows.y+height>0 && x+rows.x<view.width && y+rows.y<view.height
                            readonly property real cx: width/2
                            readonly property real cy: height/2
                            readonly property real ring: Math.max(40,Math.min(width,height)*0.32)
                            readonly property real stepSize: Math.min(106, Math.max(56, (width-114)/Math.max(1,n)))
                            readonly property int columns: Math.max(1,Math.min(4, Math.floor(width/78),Math.ceil(Math.sqrt(n))))
                            readonly property real cell: Math.min(92,(width-12)/columns,Math.max(36,(height-116)/Math.max(1,Math.ceil(n/columns))))
                            readonly property int capacity: rows.radial ? Math.max(3,Math.floor(6.28*ring/59)) : rows.across ? columns*Math.max(1,Math.floor((height-116)/cell)) : Math.max(1,Math.floor((width-104)/stepSize))
                            readonly property int first: Math.floor(cursor/capacity)*capacity
                            readonly property int amount: Math.min(capacity,n-first)
                            readonly property real unit: rows.radial ? Math.min(82,ring*0.43,3.85*ring/Math.max(1,amount)) : rows.across ? cell*0.68 : stepSize*0.59
                            readonly property real centre: rows.across ? cx : Math.max(34,(width-amount*stepSize-76)/2+26)
                            MouseArea {
                                anchors.fill: parent
                                onWheel: e=>body.wheel(e,lane)
                                onClicked: body.choice=lane.index
                            }
                            Rectangle {
                                width: lane.receiving ? 66 : 52; height: width; radius: width/2
                                x: lane.centre-width/2
                                y: lane.cy-height/2-(rows.orbitMotion===3 ? Math.ceil(lane.amount/lane.columns)*lane.cell/2+36 : 0)
                                color: lane.receiving || lane.selected ? root.accent : root.high
                                Behavior on width { Glide {} }
                                Behavior on color { Tint {} }
                                Label {
                                    anchors.centerIn: parent; width: parent.width-6
                                    horizontalAlignment: Text.AlignHCenter
                                    text: lane.modelData?.name || String(lane.index+1)
                                    elide: Text.ElideRight; font.pixelSize: 19; font.bold: true
                                    color: lane.receiving || lane.selected ? root.ink : root.fg
                                }
                                MouseArea {
                                    anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                    onClicked: root.choose(lane.modelData,null)
                                    onWheel: e=>body.wheel(e,lane)
                                }
                            }
                            Label {
                                x: lane.centre-width/2; y: lane.cy+32-(rows.orbitMotion===3 ? Math.ceil(lane.amount/lane.columns)*lane.cell/2+36 : 0)
                                visible: lane.n===0 || lane.n>lane.capacity
                                text: lane.n===0 ? "Empty" : (1+Math.floor(lane.first/lane.capacity))+" / "+Math.ceil(lane.n/lane.capacity)
                                color: root.sub; font.pixelSize: 12
                            }
                            Repeater {
                                model: lane.clients
                                delegate: Item {
                                    id: slotItem
                                    required property int index
                                    required property var modelData
                                    readonly property int i: index-lane.first
                                    visible: i>=0 && i<lane.amount
                                    onVisibleChanged: if (!visible && lane.hoverIndex===index) lane.hoverIndex=-1
                                    readonly property string app: modelData?.lastIpcObject?.class || modelData?.wayland?.appId || "Window"
                                    readonly property real angle: 6.283185*i/Math.max(1,lane.amount)-1.570796
                                    readonly property real distance: lane.focusIndex<0 ? 99 : Math.abs(index-lane.focusIndex)
                                    readonly property real gap: rows.radial && distance<lane.amount ? Math.min(distance,lane.amount-distance) : distance
                                    readonly property bool hot: gap===0
                                    readonly property real zoom: !rows.dock || body.dragging ? 0 : gap===0 ? 1 : gap===1 ? 0.38 : 0
                                    readonly property real intro: Math.min(1,Math.max(0,(root.reveal-0.025*Math.min(8,i+lane.index))/0.78))
                                    readonly property real easeIn: 1-Math.pow(1-intro,3)
                                    readonly property real spread: rows.radial ? lane.ring*easeIn : 0
                                    readonly property real gridX: (i%lane.columns-(Math.min(lane.columns,lane.amount-lane.columns*Math.floor(i/lane.columns))-1)/2)*lane.cell
                                    readonly property real gridY: (Math.floor(i/lane.columns)-(Math.ceil(lane.amount/lane.columns)-1)/2)*lane.cell
                                    width: lane.unit*1.29; height: width
                                    x: (rows.radial ? lane.cx+Math.cos(angle)*spread : rows.across ? lane.cx+gridX*easeIn : lane.centre+76+(i+0.5)*lane.stepSize)-width/2
                                    y: lane.cy-height/2+(rows.radial ? Math.sin(angle)*spread : rows.across ? gridY*easeIn : 21*(1-easeIn))
                                    z: hot ? 3 : 1
                                    opacity: body.moving===modelData ? 0.28 : intro
                                    Item {
                                        id: glyph
                                        width: lane.unit; height: width
                                        anchors.centerIn: parent
                                        anchors.horizontalCenterOffset: rows.radial ? Math.cos(slotItem.angle)*slotItem.zoom*width*0.22 : 0
                                        anchors.verticalCenterOffset: (rows.radial ? Math.sin(slotItem.angle) : -1)*slotItem.zoom*width*0.22
                                        scale: (mouse.pressed ? 0.88 : (slotItem.hot ? 1.08 : 1)+0.35*slotItem.zoom)*(0.7+0.3*slotItem.easeIn)
                                        Behavior on scale { NumberAnimation { duration: 170; easing.type: Easing.OutCubic } }
                                        Behavior on anchors.horizontalCenterOffset { Glide {} }
                                        Behavior on anchors.verticalCenterOffset { Glide {} }
                                        Image {
                                            id: iconImage
                                            anchors.fill: parent
                                            source: slotItem.visible && lane.visible ? rows.iconFor(slotItem.app,slotItem.modelData?.wayland?.appId || slotItem.modelData?.lastIpcObject?.initialClass) : ""
                                            sourceSize: Qt.size(128,128); fillMode: Image.PreserveAspectFit
                                            smooth: true; cache: true
                                        }
                                        Label {
                                            anchors.centerIn: parent
                                            visible: iconImage.status===Image.Error || iconImage.status===Image.Null
                                            text: slotItem.app.split(".").pop().slice(0,2).toUpperCase()
                                            font.bold: true; font.pixelSize: Math.max(10,parent.width*0.44); color: root.accent
                                        }
                                        Rectangle {
                                            anchors.top: parent.bottom; anchors.topMargin: 4; anchors.horizontalCenter: parent.horizontalCenter
                                            height: 4; radius: 2; width: slotItem.hot ? 18 : 0; color: root.accent
                                            Behavior on width { Glide {} }
                                        }
                                    }
                                    MouseArea {
                                        id: mouse
                                        anchors.fill: parent; hoverEnabled: true; preventStealing: true
                                        cursorShape: body.dragging ? Qt.ClosedHandCursor : Qt.PointingHandCursor
                                        property point start
                                        property bool moved: false
                                        onEntered: if (!body.dragging) lane.hoverIndex=slotItem.index
                                        onExited: if (lane.hoverIndex===slotItem.index) lane.hoverIndex=-1
                                        onWheel: e=>body.wheel(e,lane)
                                        onPressed: e=>{start=mapToItem(body,e.x,e.y); moved=false}
                                        onPositionChanged: e=>{
                                            if (!pressed) return
                                            const p=mapToItem(body,e.x,e.y)
                                            if (!moved && Math.hypot(p.x-start.x,p.y-start.y)>10) {
                                                moved=true; body.moving=slotItem.modelData; body.origin=lane.index
                                            }
                                            if (moved && body.dragging) {body.pointer=p;body.destinationIndex=body.dropAt(p)}
                                        }
                                        onCanceled: body.cancelDrag()
                                        onReleased: e=>{if (moved && body.dragging) body.drop(mapToItem(body,e.x,e.y))}
                                        onClicked: if (!moved && slotItem.modelData) root.choose(lane.modelData,slotItem.modelData)
                                    }
                                }
                            }
                            Label {
                                width: Math.min(340,lane.width-24)
                                x: lane.cx-width/2
                                y: rows.radial ? Math.min(lane.height-22,lane.cy+lane.ring+lane.unit*1.05) : rows.across ? lane.cy+Math.ceil(lane.amount/lane.columns)*lane.cell/2+10 : lane.height-24
                                horizontalAlignment: Text.AlignHCenter
                                elide: Text.ElideMiddle; font.pixelSize: 14
                                visible: lane.hoverIndex>=0 && !body.dragging
                                text: lane.clients[lane.hoverIndex]?.title || lane.clients[lane.hoverIndex]?.lastIpcObject?.class || ""
                            }
                        }
                    }
                }
            }
"""

def current(source):
    hit = re.search(re.escape(MARK) + r'([1-5])\b', source)
    return int(hit[1]) if hit else 0


def render(source, style):
    if style not in range(1, 6):
        raise ValueError("Choose one of the five motion styles.")
    if current(source):
        return source.replace(MARK + str(current(source)), MARK + str(style), 1)
    if "// Orbit Material overview" not in source or source.count("id: lanes") != 1:
        raise ValueError("An Orbit Material overview is required. Existing files were preserved.")
    start = source.index("                Item {\n                    id: rows")
    end = source.index("            Rectangle {\n                anchors.bottom: parent.bottom; anchors.horizontalCenter: parent.horizontalCenter", start)
    source = source[:start] + VIEW.replace(MARK + "5", MARK + str(style)) + "\n" + source[end:]
    start = source.index("                const ry=p.y-view.y-rows.y")
    end = source.index("            function cancelDrag", start)
    source = source[:start] + """                const pos=rows.across ? p.x-view.x-rows.x : p.y-view.y-rows.y
                if (pos<0 || pos%rows.pitch>=rows.pitch-18) return -1
                const dest=Math.floor(pos/rows.pitch)
                return dest<count ? dest : -1
            }
""" + source[end:]
    source = source.replace("&& (body.pointer.y<view.y+32 || body.pointer.y>view.y+view.height-32)",
                            "&& (rows.across ? (body.pointer.x<32 || body.pointer.x>view.width-32) : (body.pointer.y<view.y+32 || body.pointer.y>view.y+view.height-32))")
    source = source.replace("body.step(body.pointer.y<view.y+32 ? -1 : 1)",
                            "body.step((rows.across ? body.pointer.x<32 : body.pointer.y<view.y+32) ? -1 : 1)")
    if "ScreencopyView" in source or "captureSource:" in source:
        raise ValueError("Unknown capture code in the overview. No changes made.")
    return source


def write(path, text):
    if path.is_symlink():
        raise ValueError("Refusing a symbolic link at " + str(path))
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as out:
        out.write(text)
        out.flush()
        os.fsync(out.fileno())
    os.replace(out.name, path)


def apply(path, state, style, default, expected):
    import hashlib
    import json
    def digest(s):
        return hashlib.sha256(s.encode()).hexdigest()
    snapshot = state / "workspace-motion.json"
    old = path.read_text() if path.exists() else None
    if old != expected or path.is_symlink() or snapshot.is_symlink():
        raise ValueError("Overview changed or linked. Reopen Orbit and review your files.")
    meta = json.loads(snapshot.read_text()) if snapshot.exists() else None
    if style == 0:
        if not meta or old is None or digest(old) != meta["installed"]:
            raise ValueError("No matching backup. Preserved the current overview.")
        new = meta["original"]
    else:
        new = render(default if old is None else old, style)
    if new == old:
        return
    if new is not None:
        with tempfile.TemporaryDirectory() as d:
            file = Path(d) / "shell.qml"
            file.write_text(new)
            subprocess.run(["/usr/lib64/qt6/libexec/qmlcachegen","-o",str(file)+"c",str(file)],check=True)
    if (path.read_text() if path.exists() else None) != old:
        raise ValueError("Overview was edited during validation.")
    if style:
        original = meta["original"] if meta and old is not None and digest(old)==meta["installed"] else old
        write(snapshot,json.dumps(dict(original=original, installed=digest(new))))
    try:
        if new is None:
            path.unlink()
        else:
            write(path,new)
    except BaseException:
        if style:
            if meta:
                write(snapshot,json.dumps(meta))
            else:
                snapshot.unlink(missing_ok=True)
        raise
    if not style:
        snapshot.unlink()


def show(studio):
    from PyQt6.QtWidgets import QDialog, QVBoxLayout, QLabel, QRadioButton, QButtonGroup, QPushButton
    w, api = studio.w, studio.o
    if w.dirty():
        raise ValueError("Apply or discard pending edits first.")
    path = api.CFG / "quickshell/orbit-overview/shell.qml"
    old = path.read_text() if path.is_file() else None
    dialog = QDialog(w)
    dialog.setWindowTitle("Workspace motion")
    dialog.setMinimumWidth(480)
    layout = QVBoxLayout(dialog)
    layout.addWidget(QLabel("One icon per window. Hover for its title."))
    choices = QButtonGroup(dialog)
    for number, (title, description) in enumerate(STYLES, 1):
        radio = QRadioButton(title)
        choices.addButton(radio, number)
        radio.setChecked(number == (current(old or "") or 5))
        layout.addWidget(radio)
        label = QLabel(description)
        label.setWordWrap(True)
        label.setContentsMargins(24,0,0,10)
        layout.addWidget(label)
    def save(number):
        if w.dirty():
            raise ValueError("Apply or discard pending edits first.")
        apply(path,api.STATE,number,api.MATERIAL_QML,old)
        dialog.accept()
        w.reload(True)
    if (api.STATE/"workspace-motion.json").exists():
        restore = QPushButton("Restore previous overview")
        restore.clicked.connect(studio.guard(lambda:save(0)))
        layout.addWidget(restore)
    button = QPushButton("Apply for next overview")
    button.clicked.connect(studio.guard(lambda:save(choices.checkedId())))
    layout.addWidget(button)
    dialog.exec()
