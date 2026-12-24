pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Wayland
import Quickshell.Io
import Caelestia.Config as CS
// Orbit Material overview
ShellRoot {
    function orbitEntry(name, alternate) {
        const ready = DesktopEntries.applications.values.length > 0
        const aliases = {"zen":"app.zen_browser.zen","zen-browser":"app.zen_browser.zen",
            "code":"com.visualstudio.code","obsidian":"md.obsidian.Obsidian",
            "ptyxis":"org.gnome.Ptyxis","nautilus":"org.gnome.Nautilus"}
        const alias = aliases[String(name).toLowerCase()]
        if (ready) for (const key of [name,alternate,alias]) {
            if (!key) continue
            const entry = DesktopEntries.heuristicLookup(key)
            if (entry?.icon) return entry
        }
        return alias ? {icon:alias} : null
    }
    function orbitIcon(icon) {
        if (!icon) return ""
        if (icon.startsWith("/")) return "file://" + icon
        if (icon.startsWith("file:")) return icon
        return Quickshell.iconPath(icon,true)
    }

    id: root
    function isSpecial(w) {
        return w?.name==="special" || !!w?.name?.startsWith("special:")
    }
    function shortName(w) {
        if (!isSpecial(w)) return w?.name ?? ""
        const n=w.name.slice(8)
        return !n || n==="special" ? "Special" : n.charAt(0).toUpperCase()+n.slice(1)
    }
    function orderSpaces(values) {
        return values.filter(w=>w).sort((a,b)=>{
            if (isSpecial(a)!==isSpecial(b)) return isSpecial(a) ? 1 : -1
            if (!isSpecial(a)) return a.id-b.id
            const x=shortName(a),y=shortName(b)
            return x===y ? a.id-b.id : x==="Special" ? -1 : y==="Special" ? 1 : x.localeCompare(y)
        })
    }
    readonly property var spaces: orderSpaces(Hyprland.workspaces.values)
    readonly property string activeSpecial: Hyprland.focusedMonitor?.lastIpcObject?.specialWorkspace?.name ?? ""
    readonly property int currentSpace: {
        const specialIndex=activeSpecial ? spaces.findIndex(w=>w.name===activeSpecial) : -1
        return specialIndex>=0 ? specialIndex : Math.max(0,spaces.findIndex(w=>w.focused))
    }
    function workspaceKey(w) {
        if (isSpecial(w)) return /^special(:[A-Za-z0-9_. -]+)?$/.test(w.name) ? w.name : ""
        return Number.isInteger(w?.id) && w.id>0 ? String(w.id) : ""
    }
    function prepareWorkspace() {
        const special=isSpecial(destination)
        if (special && destination.name!==activeSpecial) {
            const key=workspaceKey(destination)
            if (!key) return false
            Hyprland.dispatch(Hyprland.usingLua ? 'hl.dsp.focus({ workspace = "'+key+'" })' : "workspace "+key)
            return true
        }
        if (!special && activeSpecial && /^special(:[A-Za-z0-9_. -]+)?$/.test(activeSpecial)) {
            const name=activeSpecial.slice(8)
            Hyprland.dispatch(Hyprland.usingLua ? 'hl.dsp.workspace.toggle_special("'+name+'")' : "togglespecialworkspace "+name)
            return true
        }
        return false
    }
    property bool leaving: false
    property var target: null
    property var destination: null
    property string address: ""

    readonly property string home: Quickshell.env("HOME")
    readonly property string stateDir: (Quickshell.env("XDG_STATE_HOME") || home+"/.local/state")+"/caelestia"

    // Orbit wallpaper palette
    property var orbitPalette: ({})
    FileView {
        path: Quickshell.env("HOME")+"/.local/state/orbit-settings/palette.json"
        watchChanges: true
        printErrors: false
        onFileChanged: reload()
        onLoaded: {
            try { root.orbitPalette=JSON.parse(text()) }
            catch (e) { root.orbitPalette=({}) }
        }
        onLoadFailed: root.orbitPalette=({})
    }

    property var orbitBase: ({})
    readonly property var colours: orbitPalette.choices?.shell ? Object.assign({},orbitBase,orbitPalette.colours) : orbitBase

    property real surfaceAlpha: 0.93
    function tone(key,fallback) {
        const hex=String(colours[key] || "").replace(/^#/,"")
        return /^[0-9a-f]{6}$/i.test(hex) ? "#"+hex : fallback
    }
    readonly property color accent: tone("primary","#24bd5c")
    readonly property color ink: tone("onPrimary","#091f11")
    readonly property color paper: tone("surface","#090c0a")
    readonly property color low: tone("surfaceContainerLow","#111713")
    readonly property color high: tone("surfaceContainerHighest","#1f2923")
    readonly property color fg: tone("onSurface","#f4f6f5")
    readonly property color sub: tone("onSurfaceVariant","#c6cec9")
    readonly property color outline: tone("outline","#859188")
    readonly property color tinted: Qt.tint(high,Qt.alpha(accent,0.13))
    readonly property color hovered: Qt.tint(high,Qt.alpha(fg,0.09))
    FileView {
        path: root.stateDir+"/scheme.json"
        watchChanges: true
        onFileChanged: reload()
        onLoaded: {
            try {
                const c=JSON.parse(text()).colours
                if (c?.primary && c?.onSurface) root.orbitBase=c
            } catch (_) {}
        }
    }
    FileView {
        path: (Quickshell.env("XDG_CONFIG_HOME") || root.home+"/.config")+"/caelestia/shell.json"
        watchChanges: true
        onFileChanged: reload()
        onLoaded: {
            try {
                const tr=JSON.parse(text()).appearance?.transparency
                root.surfaceAlpha=tr?.enabled ? Math.max(0.72,Math.min(1,Number(tr.layers ?? 0.8)+0.16)) : 1
            } catch (_) {}
        }
    }

    component Label: Text {
        color: root.fg
        font.family: CS.Tokens.font.body.medium.family
        font.pixelSize: 15
        textFormat: Text.PlainText
        verticalAlignment: Text.AlignVCenter
    }
    component SymbolText: Label {
        font.family: CS.Tokens.font.icon.builders.extraLarge.weight(Font.Bold).build().family
        font.variableAxes: ({ "FILL": 1, "GRAD": -25, "wght": 600 })
        font.pixelSize: 23
        font.preferShaping: true
    }
    component Glide: NumberAnimation {
        duration: CS.Tokens.anim.durations.expressiveFastSpatial
        easing: CS.Tokens.anim.expressiveFastSpatial
    }
    component Tint: ColorAnimation {
        duration: CS.Tokens.anim.durations.expressiveFastEffects
        easing: CS.Tokens.anim.expressiveFastEffects
    }
    property real appear: 0
    property real reveal: 0
    property real retreat: 0
    // One clock keeps all icons evenly spaced during both half-turns.
    property real lockTurn: 0
    readonly property real landing: Math.max(0,Math.min(1,(lockTurn-0.50)*2))
    readonly property real settle: landing*landing*(3-2*landing)
    readonly property color secondary: tone("secondary",root.accent)
    readonly property color secondarySurface: tone("secondaryContainer",root.high)
    readonly property color secondaryInk: tone("onSecondaryContainer",root.fg)
    readonly property real unfold: 1-Math.pow(1-Math.min(1, reveal),3)
    readonly property real fold: retreat*retreat*(3-2*retreat)
    property int createId: 0
    IpcHandler {
        target: "overview"
        function close(): void { root.dismiss() }
    }
    function dismiss() {
        if (leaving) return
        leaving=true
        enter.stop()
        exitMotion.start()
    }
    ParallelAnimation {
        id: enter
        running: true
        NumberAnimation {
            target: root; property: "lockTurn"; to: 1
            duration: rows.radial ? Math.round(0.91*(CS.Tokens.anim.durations.expressiveFastSpatial+CS.Tokens.anim.durations.expressiveDefaultSpatial)) : 0
            easing.type: Easing.InOutSine
        }
        NumberAnimation { target: root; property: "appear"; to: 1; duration: CS.Tokens.anim.durations.expressiveDefaultEffects; easing: CS.Tokens.anim.expressiveDefaultEffects }
        NumberAnimation { target: root; property: "reveal"; to: 1; easing.type: Easing.Linear; duration: CS.Tokens.anim.durations.expressiveFastSpatial+0 }
    }
    ParallelAnimation {
        id: exitMotion
        NumberAnimation { target: root; property: "retreat"; to: 1; duration: 190; easing.type: Easing.Linear }
        NumberAnimation { target: root; property: "appear"; to: 0; duration: 190; easing.type: Easing.InQuad }
        onFinished: {
            panel.visible=false
            if (root.destination || root.target || root.createId) focusDelay.start()
            else Qt.quit()
        }
    }
    function choose(ws, client) {
        if (!ws || leaving) return
        destination = ws
        target = client
        const raw = String(client?.address || client?.lastIpcObject?.address || "").replace(/^0x/i, "")
        address = /^[0-9a-f]+$/i.test(raw) ? "0x" + raw : ""
        dismiss()
    }
    Timer {
        id: focusDelay
        interval: 35
        property int attempts: 0
        onTriggered: {
            if (attempts===0 && root.prepareWorkspace()) {
                attempts++
                restart()
                return
            }
            const expected=root.isSpecial(root.destination) ? root.destination.name : ""
            if (attempts>0 && attempts<7 && root.activeSpecial!==expected) {
                attempts++
                restart()
                return
            }
            if (root.createId) {
                Hyprland.dispatch(Hyprland.usingLua ? 'hl.dsp.focus({ workspace = "' + root.createId + '" })' : "workspace "+root.createId)
            } else if (root.address && root.target) {
                const selector = "address:" + root.address
                Hyprland.dispatch(Hyprland.usingLua
                    ? 'hl.dsp.focus({ window = "' + selector + '" })'
                    : "focuswindow " + selector)
                verify.start()
            } else if (root.target?.wayland) root.target.wayland.activate()
            else if (root.destination && !root.isSpecial(root.destination)) root.destination.activate()
            finish.start()
        }
    }
    Timer {
        id: verify
        interval: 160
        onTriggered: {
            if (root.target?.wayland && !root.target.activated && Hyprland.activeToplevel !== root.target)
                root.target.wayland.activate()
        }
    }
    Timer { id: finish; interval: 300; onTriggered: Qt.quit() }
    PanelWindow {
        id: panel
        screen: Quickshell.screens.find(s => s.name === Hyprland.focusedMonitor?.name) ?? Quickshell.screens[0]
        anchors { top: true; bottom: true; left: true; right: true }
        exclusionMode: ExclusionMode.Ignore
        WlrLayershell.namespace: "orbit-overview"
        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.keyboardFocus: root.leaving ? WlrKeyboardFocus.None : WlrKeyboardFocus.Exclusive
        color: "transparent"
        // Orbit live desktop. The compositor blurs only the layers behind this one.
        Rectangle {
            anchors.fill: parent
            opacity: root.appear
            gradient: Gradient {
                GradientStop { position: 0.0; color: Qt.alpha(root.paper,0.46) }
                GradientStop { position: 0.24; color: Qt.alpha(root.paper,0.29) }
                GradientStop { position: 0.53; color: Qt.alpha(root.paper,0.24) }
                GradientStop { position: 0.80; color: Qt.alpha(root.paper,0.30) }
                GradientStop { position: 1.0; color: Qt.alpha(root.paper,0.50) }
            }
        }
        MouseArea { anchors.fill: parent; onClicked: root.dismiss() }
        Item {
            id: body
            anchors.centerIn: parent
            width: parent.width * 0.92
            height: parent.height * 0.93
            focus: true
            property int count: root.spaces.length
            property int choice: -1
            property var pointerLane: null
            property bool usingMouse: false
            function clearPointer() {
                if (pointerLane) pointerLane.hoverIndex=-1
                pointerLane=null
            }
            readonly property int selected: choice<0 ? root.currentSpace : Math.min(choice,count-1)
            readonly property int nextId: root.spaces.reduce((n,w)=>Math.max(n,w.id),0)+1
            readonly property int rowHeight: Math.floor(Math.min(view.height,Math.max(158,(view.height+18)/Math.min(5,Math.max(1,count))-18),width*0.43))
            readonly property int stride: rowHeight+18
            property var moving: null
            property int origin: -1
            property point pointer: Qt.point(0,0)
            property int destinationIndex: -1
            property bool dragging: moving !== null
            property real dx: 0
            property real dy: 0
            enabled: !root.leaving
            opacity: root.appear
            scale: 0.942+0.058*root.unfold-0.044*root.fold
            transform: Translate { y: 18*(1-root.unfold)+10*root.fold }
            readonly property bool compact: width<980
            function step(d) { choice=Math.max(0,Math.min(count-1,selected+d)) }
            function wheel(e, lane) {
                usingMouse=false; clearPointer()
                const x=e.pixelDelta.x || e.angleDelta.x
                const y=e.pixelDelta.y || e.angleDelta.y
                const shift=!!(e.modifiers & Qt.ShiftModifier)
                if (lane && (shift || Math.abs(x)>Math.abs(y))) {
                    dx+=shift ? y : x
                    if (Math.abs(dx)>=75) { lane.shift(dx>0 ? -1 : 1); dx=0 }
                } else {
                    dy+=y
                    if (Math.abs(dy)>=75) { step(dy>0 ? -1 : 1); dy=0 }
                }
                clearWheel.restart()
                e.accepted=true
            }
            Timer { id: clearWheel; interval: 170; onTriggered: {body.dx=0;body.dy=0} }
            function dropAt(p) {
                if (p.x>=plus.x && p.x<=plus.x+plus.width && p.y>=plus.y && p.y<=plus.y+plus.height) return count
                if (p.y<view.y || p.y>view.y+view.height || p.x<0 || p.x>width) return -1
                const pos=rows.across ? p.x-view.x-rows.x : p.y-view.y-rows.y
                if (pos<0 || pos%rows.pitch>=rows.pitch-18) return -1
                const dest=Math.floor(pos/rows.pitch)
                return dest<count ? dest : -1
            }
            function cancelDrag() { moving=null; origin=-1; destinationIndex=-1 }
            function drop(p) {
                const index=dropAt(p), c=moving, from=origin
                cancelDrag()
                if (!c || index<0 || index===from) return
                const dest=index===count ? String(nextId) : root.workspaceKey(root.spaces[index])
                const addr=String(c.address || c.lastIpcObject?.address || "").replace(/^0x/i,"")
                if (!dest || !/^[a-f0-9]+$/i.test(addr)) return
                Hyprland.dispatch(Hyprland.usingLua
                    ? 'hl.dsp.window.move({ window = "address:0x'+addr+'", workspace = "'+dest+'", follow = false })'
                    : "movetoworkspacesilent "+dest+",address:0x"+addr)
                refresh.restart()
            }
            Timer { id: refresh; interval: 160; onTriggered: { Hyprland.refreshWorkspaces(); Hyprland.refreshToplevels() } }
            Timer {
                running: body.dragging && body.pointer.y>=view.y && body.pointer.y<=view.y+view.height
                    && (rows.across ? (body.pointer.x<32 || body.pointer.x>view.width-32) : (body.pointer.y<view.y+32 || body.pointer.y>view.y+view.height-32))
                interval: 380; repeat: true
                onTriggered: body.step((rows.across ? body.pointer.x<32 : body.pointer.y<view.y+32) ? -1 : 1)
            }
            Keys.onPressed: event => {
                const k=event.key, lane=lanes.itemAt(selected)
                if ([Qt.Key_Up,Qt.Key_Down,Qt.Key_Left,Qt.Key_Right].includes(k)) { usingMouse=false; clearPointer() }
                if ((event.modifiers & Qt.MetaModifier) && !(event.modifiers & (Qt.ShiftModifier | Qt.ControlModifier | Qt.AltModifier)) && (k===Qt.Key_Down || k===Qt.Key_Up)) {
                    if (k===Qt.Key_Down) { cancelDrag(); root.dismiss() }
                } else if (k===Qt.Key_Escape) { if (dragging) cancelDrag(); else root.dismiss() }
                else if (k===Qt.Key_Down || k===Qt.Key_Up) step(k===Qt.Key_Down ? 1 : -1)
                else if (k===Qt.Key_Left || k===Qt.Key_Right) lane?.shift(k===Qt.Key_Left ? -1 : 1)
                else if (k===Qt.Key_Return || k===Qt.Key_Enter) {
                    const dest=pointerLane || lane
                    root.choose(dest?.modelData ?? root.spaces[selected],dest?.clients[dest.focusIndex] ?? null)
                }
                else if (k>=Qt.Key_1 && k<=Qt.Key_9) root.choose(root.spaces.find(w=>w.id===k-Qt.Key_0),null)
                else return
                event.accepted=true
            }

            Row {
                spacing: 13
                Rectangle {
                    width: 48; height: 48; radius: 17; color: root.tinted
                    SymbolText { anchors.centerIn: parent; text: "workspaces"; color: root.accent; font.pixelSize: 27 }
                }
                Label {
                    height: 48; text: "Workspaces"; font.pixelSize: body.compact ? 24 : 30
                    font.family: CS.Tokens.font.headline.large.family; font.weight: Font.DemiBold
                }
            }
            Rectangle {
                anchors.horizontalCenter: parent.horizontalCenter
                width: strip.width+12; height: 48; radius: 24
                visible: width<body.width-550 && body.count>0
                color: Qt.alpha(root.low,0.93)
                Row {
                    id: strip
                    scale: 0.87+0.13*root.unfold-0.08*root.fold
                    anchors.centerIn: parent; spacing: 4
                    Repeater {
                        model: root.spaces
                        Rectangle {
                            id: chip
                            required property int index
                            required property var modelData
                            readonly property bool current: index===body.selected
                            width: root.isSpecial(modelData) ? Math.min(148,Math.max(88,chipText.implicitWidth+28)) : current ? 60 : 38; height: 36; radius: current ? 14 : 18
                            color: current ? root.accent : numberMouse.containsMouse ? root.hovered : "transparent"
                            Behavior on width { Glide {} }
                            Behavior on radius { Glide {} }
                            Behavior on color { Tint {} }
                            Label {
                                id: chipText; anchors.centerIn: parent; text: root.shortName(chip.modelData)
                                width: parent.width-6; elide: Text.ElideRight; horizontalAlignment: Text.AlignHCenter
                                color: chip.current ? root.ink : root.sub; font.weight: Font.DemiBold
                            }
                            MouseArea { id: numberMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: body.choice=chip.index }
                        }
                    }
                }
            }
            Rectangle {
                id: plus
                anchors.right: closeButton.left; anchors.rightMargin: 12
                width: body.compact ? 48 : 190; height: 48; radius: body.destinationIndex===body.count ? 14 : 24
                color: plusMouse.containsMouse ? Qt.tint(root.accent,Qt.alpha(root.ink,0.10)) : root.accent
                scale: plusMouse.pressed ? 0.95 : body.destinationIndex===body.count ? 1.055 : 1
                Behavior on scale { Glide {} }
                Behavior on radius { Glide {} }
                Behavior on color { Tint {} }
                Row {
                    anchors.centerIn: parent; spacing: 7
                    SymbolText { text: "add"; color: root.ink; height: 28 }
                    Label { visible: !body.compact; height: 28; text: "New workspace"; font.weight: Font.DemiBold; color: root.ink }
                }
                MouseArea {
                    id: plusMouse
                    anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                    onClicked: { root.createId=body.nextId; root.dismiss() }
                }
            }
            Rectangle {
                id: closeButton
                anchors.right: parent.right; width: 48; height: 48; radius: 24
                color: closeMouse.containsMouse ? root.hovered : root.high
                Behavior on color { Tint {} }
                SymbolText { anchors.centerIn: parent; text: "close" }
                MouseArea { id: closeMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.dismiss() }
            }
            Item {
                id: view
                y: 72; width: parent.width; height: parent.height-132
                clip: true
                MouseArea { anchors.fill: parent; onWheel: e=>body.wheel(e,null); onClicked: root.dismiss() }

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
                            readonly property int focusIndex: hoverIndex>=0 ? hoverIndex : selected && !body.pointerLane ? cursor : -1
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
                            // Only inspect visible slots in the lane under the pointer.
                            // Their centres stay fixed while the child glyph magnifies.
                            // Filter only the visual position. Clicks use the real cursor.
                            property point followPoint: Qt.point(0,0)
                            property point goal: Qt.point(0,0)
                            readonly property bool tracking: pointerZone.containsMouse && body.usingMouse && pointerZone.settled && !body.dragging && !root.leaving
                            property real blend: tracking ? 1 : 0
                            Behavior on blend { NumberAnimation { duration: 118; easing.type: Easing.OutCubic } }
                            readonly property real reach: Math.max(88,unit*2.38)
                            function follow(px,py) {
                                goal=Qt.point(px,py)
                                const dx=px-followPoint.x,dy=py-followPoint.y
                                if (blend<0.01 || dx*dx+dy*dy>reach*reach*4) {
                                    followPoint=goal
                                    spring.running=false
                                } else if (!spring.running && dx*dx+dy*dy>0.01) spring.running=true
                            }
                            FrameAnimation {
                                id: spring
                                running: false
                                onTriggered: {
                                    const p=lane.followPoint, g=lane.goal
                                    const dx=g.x-p.x, dy=g.y-p.y
                                    if (!lane.tracking || dx*dx+dy*dy<0.09) {
                                        lane.followPoint=g
                                        running=false
                                        return
                                    }
                                    const k=1-Math.exp(-Math.min(0.05,Math.max(0.001,frameTime))/0.032)
                                    lane.followPoint=Qt.point(p.x+k*dx,p.y+k*dy)
                                }
                            }
                            function nearest(px,py) {
                                const radius=Math.max(42,unit*1.14)
                                let best=-1, score=Infinity
                                for (let j=first;j<first+amount;j++) {
                                    const s=slotsByIndex.itemAt(j)
                                    if (!s || !s.visible || s.opacity<0.12) continue
                                    const dx=px-s.x-s.width/2, dy=py-s.y-s.height/2
                                    const d=dx*dx+dy*dy
                                    if (d>radius*radius) continue
                                    const cost=d-(j===hoverIndex ? Math.min(240,unit*4) : 0)
                                    if (cost<score) { best=j; score=cost }
                                }
                                return best
                            }
                            function highlight(j) {
                                if (j<0) {
                                    if (body.pointerLane===lane) body.clearPointer()
                                    return
                                }
                                if (body.pointerLane!==lane) {
                                    body.clearPointer()
                                    body.pointerLane=lane
                                }
                                hoverIndex=j
                            }
                            MouseArea {
                                id: pointerZone
                                anchors.fill: parent
                                anchors.margins: -8
                                z: 4
                                hoverEnabled: true
                                preventStealing: true
                                cursorShape: body.dragging ? Qt.ClosedHandCursor : lane.hoverIndex>=0 ? Qt.PointingHandCursor : Qt.ArrowCursor
                                property point start
                                property var held: null
                                property bool moved: false
                                readonly property bool settled: rows.radial ? root.lockTurn>=0.999 : root.reveal>=0.999
                                function track() {
                                    if (containsMouse && !pressed && !body.dragging && settled) {
                                        body.usingMouse=true
                                        lane.follow(mouseX+x,mouseY+y)
                                        lane.highlight(lane.nearest(mouseX+x,mouseY+y))
                                    }
                                }
                                onSettledChanged: if (settled) Qt.callLater(track)
                                onEntered: track()
                                onExited: if (!pressed) lane.highlight(-1)
                                onWheel: e=>body.wheel(e,lane)
                                onPressed: e=>{
                                    const j=lane.nearest(e.x+x,e.y+y)
                                    lane.highlight(j)
                                    held=j<0 ? null : slotsByIndex.itemAt(j)?.modelData ?? null
                                    start=mapToItem(body,e.x,e.y)
                                    moved=false
                                }
                                onPositionChanged: e=>{
                                    if (!pressed) { track(); return }
                                    if (!held) return
                                    const p=mapToItem(body,e.x,e.y)
                                    if (!moved && Math.hypot(p.x-start.x,p.y-start.y)>10) {
                                        moved=true; body.moving=held; body.origin=lane.index
                                        lane.highlight(-1)
                                    }
                                    if (moved && body.dragging) {body.pointer=p;body.destinationIndex=body.dropAt(p)}
                                }
                                onCanceled: { held=null; moved=true; body.cancelDrag(); lane.highlight(-1) }
                                onReleased: e=>{
                                    const client=held
                                    held=null
                                    if (moved && body.dragging) body.drop(mapToItem(body,e.x,e.y))
                                    else if (!moved && client && lane.clients.some(c=>c===client || (client.address && c.address===client.address))) root.choose(lane.modelData,client)
                                    else if (!moved && !client && containsMouse) body.choice=lane.index
                                    if (!containsMouse) lane.highlight(-1)
                                }
                            }
                            Rectangle {
                                id: orbitHub
                                z: 5
                                readonly property bool activeHub: lane.receiving || lane.selected
                                width: lane.receiving ? 66 : rows.radial ? 60 : 52
                                height: width
                                radius: rows.radial ? width*(0.25+0.25*root.settle) : width/2
                                property real pop: lane.receiving ? 1.12 : lane.selected ? 1.04 : 0.94
                                scale: pop*(0.65+0.35*root.unfold)*(1-0.21*root.fold)
                                Behavior on pop { NumberAnimation { duration: 210; easing.type: Easing.OutBack; easing.overshoot: 0.7 } }
                                x: lane.centre-width/2
                                y: lane.cy-height/2-(rows.orbitMotion===3 ? Math.ceil(lane.amount/lane.columns)*lane.cell/2+36 : 0)
                                color: activeHub ? root.accent : root.secondarySurface
                                Behavior on width { Glide {} }
                                Behavior on color { Tint {} }
                                Label {
                                    anchors.centerIn: parent; width: parent.width-6
                                    horizontalAlignment: Text.AlignHCenter
                                    text: root.isSpecial(lane.modelData) ? root.shortName(lane.modelData).charAt(0) : lane.modelData?.name || String(lane.index+1)
                                    elide: Text.ElideRight
                                    font: CS.Tokens.font.headline.builders.large.scale(rows.radial ? 0.91 : 0.72).width(30).build()
                                    color: orbitHub.activeHub ? root.ink : root.secondaryInk
                                    opacity: rows.radial ? root.settle : 1
                                    scale: 0.78+0.22*opacity
                                }
                                SymbolText {
                                    anchors.centerIn: parent
                                    text: "workspaces"
                                    font.pixelSize: 30
                                    color: orbitHub.activeHub ? root.ink : root.secondaryInk
                                    rotation: 360*root.lockTurn
                                    opacity: rows.radial ? 1-root.settle : 0
                                    visible: opacity>0
                                }
                                MouseArea {
                                    anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                    onClicked: root.choose(lane.modelData,null)
                                    onWheel: e=>body.wheel(e,lane)
                                }
                            }
                            Label {
                                x: lane.centre-width/2; y: lane.cy+32-(rows.orbitMotion===3 ? Math.ceil(lane.amount/lane.columns)*lane.cell/2+36 : 0)
                                visible: root.isSpecial(lane.modelData) || lane.n===0 || lane.n>lane.capacity
                                width: rows.radial ? Math.max(70,lane.ring*1.12) : 74
                                horizontalAlignment: Text.AlignHCenter
                                elide: Text.ElideRight
                                text: {
                                    const title=root.isSpecial(lane.modelData) ? root.shortName(lane.modelData) : ""
                                    const info=lane.n===0 ? "Empty" : lane.n>lane.capacity ? (1+Math.floor(lane.first/lane.capacity))+" / "+Math.ceil(lane.n/lane.capacity) : ""
                                    return title && info ? title+" · "+info : title || info
                                }
                                color: root.sub; font.pixelSize: 12
                            }
                            Repeater {
                                id: slotsByIndex
                                model: lane.clients
                                delegate: Item {
                                    id: slotItem
                                    required property int index
                                    required property var modelData
                                    readonly property int i: index-lane.first
                                    visible: i>=0 && i<lane.amount
                                    onVisibleChanged: if (!visible && lane.hoverIndex===index) lane.highlight(-1)
                                    readonly property string app: modelData?.lastIpcObject?.class || modelData?.wayland?.appId || "Window"
                                    readonly property real angle: 2*Math.PI*(i/Math.max(1,lane.amount)+root.lockTurn)-Math.PI/2+0.20*retract
                                    readonly property real ringScale: (0.52+0.22*root.unfold+0.26*root.settle+0.045*Math.sin(Math.PI*root.landing))*(1-0.52*retract)
                                    readonly property real distance: lane.focusIndex<0 ? 99 : Math.abs(index-lane.focusIndex)
                                    readonly property real gap: rows.radial && distance<lane.amount ? Math.min(distance,lane.amount-distance) : distance
                                    readonly property bool hot: gap===0
                                    readonly property real zoom: !rows.dock || body.dragging || (rows.radial && root.lockTurn<0.999) ? 0 : gap===0 ? 1 : gap===1 ? 0.38 : 0
                                    readonly property real delay: Math.min(0.22,0.024*Math.max(0,i)+0.023*(lane.index%3))
                                    readonly property real intro: Math.min(1,Math.max(0,(root.reveal-delay)/0.78))
                                    readonly property real retract: Math.max(0,Math.min(1,(root.fold-0.14+delay*0.64)/0.86))
                                    readonly property real travel: (easeIn+0.045*Math.sin(3.141593*intro)*intro)*(1-0.52*retract)
                                    scale: (rows.radial ? (0.48+0.52*easeIn)*ringScale : 0.60+0.40*easeIn)*(1-0.34*retract)
                                    readonly property real easeIn: 1-Math.pow(1-intro,3)
                                    readonly property real spread: rows.radial ? lane.ring*ringScale : 0
                                    readonly property real gridX: (i%lane.columns-(Math.min(lane.columns,lane.amount-lane.columns*Math.floor(i/lane.columns))-1)/2)*lane.cell
                                    readonly property real gridY: (Math.floor(i/lane.columns)-(Math.ceil(lane.amount/lane.columns)-1)/2)*lane.cell
                                    width: lane.unit*1.29; height: width
                                    x: (rows.radial ? lane.cx+Math.cos(angle)*spread : rows.across ? lane.cx+gridX*travel : lane.centre+76+(i+0.5)*lane.stepSize)-width/2
                                    y: lane.cy-height/2+(rows.radial ? Math.sin(angle)*spread : rows.across ? gridY*travel : 25*(1-easeIn)+16*retract)
                                    z: hot ? 3 : 1
                                    opacity: (body.moving===modelData ? 0.28 : Math.min(1,intro*1.75))*(1-retract)
                                    Item {
                                        id: glyph
                                        width: lane.unit; height: width
                                        anchors.centerIn: parent
                                        // Smooth radial falloff lets two neighbours share the lift.
                                        readonly property bool live: slotItem.visible && lane.blend>0
                                        readonly property real dx: live ? lane.followPoint.x-slotItem.x-slotItem.width/2 : 0
                                        readonly property real dy: live ? lane.followPoint.y-slotItem.y-slotItem.height/2 : 0
                                        readonly property real proximity: {
                                            if (!live) return 0
                                            const t=Math.max(0,1-(dx*dx+dy*dy)/(lane.reach*lane.reach))
                                            return t*t*lane.blend
                                        }
                                        property real keyLift: !body.usingMouse ? slotItem.zoom : 0
                                        Behavior on keyLift { NumberAnimation { duration: 145; easing.type: Easing.OutCubic } }
                                        property real emphasis: slotItem.hot ? 1 : 0
                                        property real squeeze: pointerZone.held===slotItem.modelData ? 0.91 : 1
                                        Behavior on emphasis { NumberAnimation { duration: 95; easing.type: Easing.OutCubic } }
                                        Behavior on squeeze { NumberAnimation { duration: 80; easing.type: Easing.OutQuad } }
                                        readonly property real pull: proximity*Math.min(0.24,width*0.42/lane.reach)
                                        readonly property real rise: width*(0.16*keyLift+0.055*proximity)
                                        anchors.horizontalCenterOffset: dx*pull+(rows.radial && rise>0 ? Math.cos(slotItem.angle)*rise : 0)
                                        anchors.verticalCenterOffset: dy*pull+(rows.radial && rise>0 ? Math.sin(slotItem.angle) : -1)*rise
                                        scale: squeeze*(1+Math.max(0.32*keyLift,(rows.dock ? 0.40 : 0.27)*proximity)+0.035*emphasis)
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
                                            height: 4; radius: 2; width: 18*glyph.emphasis; color: root.secondary
                                        }
                                    }

                                }
                            }
                            Label {
                                width: Math.min(340,lane.width-24)
                                x: lane.cx-width/2
                                y: rows.radial ? Math.min(lane.height-22,lane.cy+lane.ring+lane.unit*1.05) : rows.across ? lane.cy+Math.ceil(lane.amount/lane.columns)*lane.cell/2+10 : lane.height-24
                                horizontalAlignment: Text.AlignHCenter
                                elide: Text.ElideMiddle; font.pixelSize: 14
                                id: orbitHint
                                property string hoveredTitle: lane.clients[lane.hoverIndex]?.title || lane.clients[lane.hoverIndex]?.lastIpcObject?.class || ""
                                onHoveredTitleChanged: if (hoveredTitle) text=hoveredTitle
                                opacity: lane.hoverIndex>=0 && !body.dragging ? 1 : 0
                                transform: Translate { y: (1-orbitHint.opacity)*4 }
                                Behavior on opacity { NumberAnimation { duration: 115; easing.type: Easing.OutCubic } }
                            }
                        }
                    }
                }
            }

            Rectangle {
                anchors.bottom: parent.bottom; anchors.horizontalCenter: parent.horizontalCenter
                height: 42; radius: 21; color: Qt.alpha(root.low,0.91)
                width: Math.min(body.width,body.dragging ? dropText.implicitWidth+44 : keys.width+44)
                Behavior on width { Glide {} }
                Row {
                    id: keys
                    scale: 0.93+0.07*root.unfold-0.05*root.fold
                    anchors.centerIn: parent; spacing: body.compact ? 18 : 32; visible: !body.dragging
                    Repeater {
                        model: [["swap_vert","Browse"],["open_with","Drag to move"],["keyboard_return","Open"],["keyboard_arrow_down","Swipe down to close"]]
                        Row {
                            required property var modelData
                            spacing: 7
                            SymbolText { text: parent.modelData[0]; color: root.accent; height: 27; font.pixelSize: 20 }
                            Label { text: parent.modelData[1]; color: root.sub; height: 27; font.pixelSize: 13 }
                        }
                    }
                }
                Label { id: dropText; anchors.centerIn: parent; visible: body.dragging; text: "Drop on a workspace or + New workspace"; color: root.accent }
            }
            Rectangle {
                visible: body.dragging; width: Math.min(320,body.width); height: 46; radius: 23
                x: Math.min(body.width-width,Math.max(0,body.pointer.x-width/2))
                y: body.pointer.y<64 ? body.pointer.y+18 : body.pointer.y-60
                color: root.accent
                SymbolText { x: 15; anchors.verticalCenter: parent.verticalCenter; text: "open_with"; color: root.ink }
                Label {
                    x: 48; anchors.verticalCenter: parent.verticalCenter
                    width: parent.width-66; elide: Text.ElideRight; color: root.ink
                    text: body.moving?.title || body.moving?.lastIpcObject?.class || "Window"
                    font.weight: Font.DemiBold
                }
            }
        }
    }
}
