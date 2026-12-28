pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Hyprland
import Quickshell.Wayland
import qs.services

PanelWindow {
    id: root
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

    anchors { top: true; bottom: true; left: true; right: true }
    exclusionMode: ExclusionMode.Ignore
    WlrLayershell.namespace: "orbit-zoom"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
    mask: Region {}
    color: "transparent"
    visible: activeSwipe && !locked
    readonly property bool locked: ShellState.orbitSecure
    property bool connected: false
    property bool activeSwipe: false
    property bool finishing: false
    property int origin: 0
    property int destination: 0
    property int anchorStep: 0
    property var pages: ({})
    property real requested: 0
    property real position: 0
    property real velocity: 0
    property real releaseFrom: 0
    property real releaseTo: 0
    property real releaseSlope: 0
    property real releaseTime: 0
    property real duration: 0
    property real strength: 1
    property real coast: 0
    property bool chaining: false
    property bool useFirst: true
    property int landing: 0
    property var output: null
    readonly property int nearest: Math.round(position)
    readonly property real fraction: position-Math.floor(position)
    readonly property real depth: Math.max(coast,4*fraction*(1-fraction))
    function ease(x) {
        const t=Math.max(0,Math.min(1,x))
        return t*t*(3-2*t)
    }
    onLockedChanged: if (locked) clear()
    IpcHandler {
        target: "orbitZoom"
        function widgetVersion(): string { return "cascade" }
        function motionVersion(): string { return "continuous" }
        function status(): string { return root.connected ? "ready" : "waiting" }
    }
    function clear() {
        safety.stop()
        activeSwipe=false
        finishing=false
        chaining=false
        landing=0
        pages=({})
        anchorStep=0
        requested=0
        position=0
        velocity=0
        coast=0
        strength=1
        destination=0
        output=null
        useFirst=true
    }
    function complete() {
        const monitor=output?.name, workspace=landing
        clear()
        if (workspace && monitor && !locked)
            Quickshell.execDetached(["qs","ipc","-c","desktop-widget-control","call",
                                     "orbitCascade_"+monitor,"landed",String(workspace)])
    }
    function begin(m,scr,ws) {
        // Rebase the next gesture without ever unmapping the overlay or
        // capturing a screenshot of our own animation.
        if (activeSwipe && output?.name===m.name && finishing && pages[releaseTo]===ws) {
            anchorStep=releaseTo
            requested=anchorStep
            finishing=false
            chaining=true
        } else {
            if (activeSwipe) clear()
            screen=scr
            output=m
            pages=({0:ws})
            Hyprland.refreshToplevels()
            activeSwipe=true
        }
        origin=ws
        destination=0
        safety.restart()
    }
    function move(dest,amount) {
        const side=Math.sign(dest-origin)
        if (dest!==destination) {
            destination=dest
            if (side && pages[anchorStep+side]!==dest) {
                const updated=Object.assign({},pages)
                updated[anchorStep+side]=dest
                pages=updated
            }
        }
        // At an outer boundary retain the small zoom resistance.
        requested=anchorStep+(side || -1)*amount
        safety.restart()
    }
    function release(commit) {
        if (!activeSwipe || finishing) return
        if (commit) landing=destination
        // A whole flick can arrive before Wayland gives us the first frame.
        // The compositor is already on the target. Never replay a late capture.
        if (!scene.item?.ready) { complete(); return }
        releaseFrom=position
        releaseTo=anchorStep+(commit ? Math.sign(destination-origin) : 0)
        const gap=releaseTo-releaseFrom
        const speed=Math.max(0,velocity*Math.sign(gap))
        duration=(0.13+0.21*Math.sqrt(Math.min(1,Math.abs(gap))))/(1+0.035*Math.min(6,speed))
        releaseSlope=Math.abs(gap)<0.001 ? 0 : Math.min(2.4,speed*duration/Math.abs(gap))
        releaseTime=0
        finishing=true
    }
    function advance(seconds) {
        const dt=Math.min(0.04,Math.max(0.001,seconds || 1/60))
        const remaining=(finishing ? releaseTo : requested)-position
        // Hold some zoom through intermediate workspaces so fast swipes
        // do not pulse to full size at every crossing.
        const floor=chaining ? 1*ease((Math.abs(remaining)-0.08)/0.52) : 0
        coast+=(floor-coast)*(1-Math.exp(-dt/0.042))
        if (coast<0.001 && floor===0) coast=0
        if (!finishing) {
            const follow=remaining*(1-Math.exp(-dt/0.031))
            // Bound catch-up only on a repeated gesture with a large backlog.
            const limit=dt*7.5
            const delta=chaining ? Math.min(limit,Math.max(-limit,follow)) : follow
            const done=Math.abs(remaining-delta)<0.00045
            velocity=done ? 0 : delta/dt
            position=done ? requested : position+delta
            strength=Math.min(1,strength+dt/0.045)
        } else {
            releaseTime+=dt
            const t=Math.min(1,releaseTime/duration)
            const f=ease(t)+releaseSlope*t*(1-t)*(1-t)
            position=releaseFrom+(releaseTo-releaseFrom)*f
            coast*=1-ease((t-0.55)/0.45)
            // Only hand off after the target has reached its real geometry.
            if (t<1) strength=Math.min(1,strength+dt/0.045)
            else strength=Math.max(0,strength-dt/0.055)
            if (strength<=0) { complete(); return }
        }
        // Once offscreen, discard the initial screen capture. It must not
        // replace the widget-free preview if the gesture reverses again.
        if (useFirst && landing && Math.abs(position)>0.82) useFirst=false
    }
    function receive(data) {
        if (data==="ready") { connected=true; return }
        if (locked) return
        const args=data.split(":")
        if (args[0]==="start") {
            const m=Hyprland.monitors.values.find(v=>v.id===Number(args[1]))
            const scr=Quickshell.screens.find(s=>s.name===m?.name)
            if (!m || !scr) { clear(); return }
            begin(m,scr,Number(args[2]))
        } else if (activeSwipe && !finishing) {
            if (args[0]==="progress") {
                const dest=Number(args[1]), value=Number(args[2])
                if (!Number.isInteger(dest) || dest<1 || !(value>=0 && value<=10000)) return
                move(dest,value/10000)
            } else if (args[0]==="commit") {
                release(Number(args[1])===destination && destination!==origin)
            } else if (args[0]==="cancel") release(false)
        }
    }
    Connections {
        target: Hyprland
        function onRawEvent(e) {
            if (e.name==="custom" && e.data.startsWith("orbitZoom:"))
                root.receive(e.data.slice(10))
        }
    }
    Timer { id: safety; interval: 12000; onTriggered: root.clear() }
    FrameAnimation {
        running: root.activeSwipe && !root.locked && (scene.item?.ready ?? false)
            && (root.finishing || root.requested!==root.position || root.strength<1 || root.coast>0)
        onTriggered: root.advance(frameTime)
    }
    Loader {
        id: scene
        anchors.fill: parent
        active: root.activeSwipe && !root.locked
        sourceComponent: Item {
            id: stage
            property bool ready: false
            // Composite the last few frames once. Fading each child independently
            // would briefly show the wallpaper through an opaque window.
            layer.enabled: root.strength<1
            opacity: root.strength
            Timer {
                interval: 85; running: !stage.ready
                onTriggered: { root.useFirst=false; stage.ready=true }
            }
            Rectangle {
                anchors.fill: parent
                visible: stage.ready
                color: "#101217"
                Image {
                    anchors.fill: parent
                    source: OrbitLive.poster || "file://" + Quickshell.env("HOME") + "/.local/state/caelestia/wallpaper/current"
                    sourceSize.width: 64
                    fillMode: Image.PreserveAspectCrop
                    smooth: true
                    asynchronous: true
                    scale: 1.08+root.depth*0.06
                    opacity: 0.28+0.15*root.depth
                }
                Rectangle {
                    anchors.fill: parent
                    gradient: Gradient {
                        GradientStop { position: 0; color: "#12141b26" }
                        GradientStop { position: 1; color: "#a5090b13" }
                    }
                }
            }
            // A slot is recycled only while it is well outside the screen.
            Repeater {
                model: 3
                delegate: Plane {
                    required property int index
                    step: root.nearest+((index-root.nearest+1)%3+3)%3-1
                    onSampled: stage.ready=true
                }
            }
        }
    }
    component Plane: Item {
        id: plane
        required property int step
        signal sampled()
        readonly property int ws: root.pages[step] ?? 0
        readonly property real distance: step-root.position
        readonly property real away: Math.abs(distance)
        readonly property bool original: step===0 && root.useFirst
        visible: ws>0 && away<0.9
        width: parent.width
        height: parent.height
        transformOrigin: Item.Center
        scale: 1-0.5*Math.max(root.coast*0.68,root.ease(away/0.6))/root.ease(0.5/0.6)
        x: Math.sign(distance)*width*away*away*(2-4*away*(1-away))
        y: -height*0.009*root.depth
        opacity: 1-0.26*root.ease((away-0.5)/0.27)
        Loader {
            anchors.fill: parent
            active: plane.ws>0 && !plane.original
            sourceComponent: WorkspaceImage { ws: plane.ws }
        }
        Loader {
            anchors.fill: parent
            active: plane.original
            sourceComponent: Item {
                ScreencopyView {
                    anchors.centerIn: parent
                    constraintSize: Qt.size(plane.width,plane.height)
                    captureSource: root.screen
                    paintCursor: false
                    live: false
                    onHasContentChanged: if (hasContent) plane.sampled()
                }
            }
        }
        Rectangle {
            anchors.fill: parent
            anchors.margins: -5
            anchors.bottomMargin: -15
            z: -1
            radius: 14
            color: "#61000000"
            opacity: root.depth
        }
        Rectangle {
            anchors.fill: parent
            z: 2
            border.color: "#66ffffff"
            border.width: 1
            color: "transparent"
            opacity: root.depth
        }
    }
    component WorkspaceImage: Rectangle {
        id: image
        required property int ws
        anchors.fill: parent
        color: "#20242b"
        clip: true
        Image {
            anchors.fill: parent
            source: OrbitLive.poster || "file://" + Quickshell.env("HOME") + "/.local/state/caelestia/wallpaper/current"
            sourceSize.width: Math.max(1,Math.round(image.width))
            fillMode: Image.PreserveAspectCrop
            asynchronous: true
        }
        // A focus change updates Hyprland's IPC objects. Keep the captured
        // model intact for this page so its delegates are not destroyed.
        property var clients: []
        property int captured: 0
        function sample() {
            if (ws<=0 || width<=0 || height<=0 || captured===ws) return
            clients=readClients()
            captured=ws
        }
        Component.onCompleted: sample()
        onWsChanged: Qt.callLater(sample)
        onWidthChanged: if (width>0) Qt.callLater(sample)
        onHeightChanged: if (height>0) Qt.callLater(sample)
        function readClients() {
            const ox=root.output?.x ?? 0, oy=root.output?.y ?? 0
            const result=[]
            for (const c of Hyprland.toplevels.values) {
                const r=c?.lastIpcObject
                if (!r || r.hidden || r.mapped===false || r.workspace?.id!==ws || !r.at || !r.size) continue
                const x=r.at[0]-ox, y=r.at[1]-oy, w=r.size[0], h=r.size[1]
                if (x>=width || y>=height || x+w<=0 || y+h<=0 || w<=0 || h<=0) continue
                result.push({alternate:c.wayland?.appId || r.initialClass,x:x,y:y,w:w,h:h,level:(r.fullscreen?3:r.floating?2:1),
                    app:r.class || c.wayland?.appId || r.initialClass || "Window",rank:r.focusHistoryID ?? 999})
            }
            return result.sort((a,b)=>a.level-b.level || b.rank-a.rank)
        }
        Repeater {
            model: image.clients
            delegate: Rectangle {
                id: box
                required property var modelData
                x: modelData.x; y: modelData.y
                width: modelData.w; height: modelData.h
                color: "#242831"; clip: true
                radius: 18
                border.width: 1; border.color: "#45ffffff"
                readonly property var entry: root.orbitEntry(modelData.app,modelData.alternate)
                readonly property real x0: Math.max(0,-x)
                readonly property real y0: Math.max(0,-y)
                Item {
                    x: box.x0; y: box.y0
                    width: Math.max(0,Math.min(box.width,image.width-box.x)-x)
                    height: Math.max(0,Math.min(box.height,image.height-box.y)-y)
                    Image {
                        id: appBadge
                        anchors.centerIn: parent
                        width: Math.min(144,parent.width*0.64,parent.height*0.64); height: width
                        sourceSize: Qt.size(160,160); fillMode: Image.PreserveAspectFit
                        source: root.orbitIcon(box.entry?.icon || box.modelData.app)
                        cache: true; smooth: true
                    }
                    Text {
                        anchors.centerIn: parent; textFormat: Text.PlainText
                        visible: appBadge.status === Image.Error || appBadge.status === Image.Null
                        text: (box.entry?.name || box.modelData.app.split(".").pop()).slice(0,2).toUpperCase()
                        color: "#dce2ef"; font.bold: true; font.pixelSize: Math.max(1, appBadge.width*0.48)
                    }
                }
            }
        }
    }
}
