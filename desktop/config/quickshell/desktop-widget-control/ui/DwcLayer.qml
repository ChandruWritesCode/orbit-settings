import QtQuick
import Quickshell.Io
import Quickshell.Hyprland
import Quickshell
import Quickshell.Wayland
import "js/Layout.js" as Layout
import "js/Modules.js" as Modules

// The desktop itself: one click-through surface per screen, above the
// wallpaper and below every window. Only the rectangles of widgets that have
// buttons (the media player, the pomodoro, the notes) take the pointer; the
// rest of the screen belongs to whatever is underneath.
PanelWindow {
    id: win

    property bool orbitTracking: false
    property string orbitPending: ""
    property real orbitTime: 600
    readonly property bool orbitAvailable: win.visible && DwcStore.shown && !DwcStore.editing
        && !DwcStore.tourOpen && !DwcStore.orbitLocked && win.ids.length>0
    readonly property var orbitRows: {
        const rows=[]
        for (const id of win.ids) {
            const y=DwcStore.items[id]?.y
            if (y!==undefined && rows.indexOf(y)<0) rows.push(y)
        }
        return rows.sort((a,b)=>a-b)
    }
    function orbitDelay(row) {
        const rank=Math.max(0,orbitRows.indexOf(row))
        return rank*Math.min(55,220/Math.max(1,orbitRows.length-1))
    }
    function orbitReset() {
        orbitWave.stop()
        orbitGuard.stop()
        orbitTracking=false
        orbitPending=""
        orbitTime=600
    }
    function orbitEvent(data) {
        const parts=data.split(":")
        if (parts[1]==="start") {
            const mon=Hyprland.monitors.values.find(m=>m.id===Number(parts[2]))
            if (mon?.name!==win.screenName) return
            orbitTracking=orbitAvailable
        } else if (orbitTracking && parts[1]==="cancel") {
            orbitTracking=false
        } else if (orbitTracking && parts[1]==="commit" && orbitAvailable) {
            orbitTracking=false
            orbitWave.stop()
            orbitPending=parts[2]
            orbitTime=0
            orbitGuard.restart()
        }
    }
    function orbitLand(workspace) {
        if (!orbitAvailable || !orbitPending || orbitPending!==workspace) return
        orbitPending=""
        orbitGuard.stop()
        orbitWave.restart()
    }
    onOrbitAvailableChanged: if (!orbitAvailable && (orbitTracking || orbitTime<600)) orbitReset()
    Connections {
        target: Hyprland
        function onRawEvent(e) {
            if (e.name==="custom" && e.data.startsWith("orbitZoom:") && !e.data.startsWith("orbitZoom:progress:"))
                win.orbitEvent(e.data)
        }
    }
    IpcHandler {
        target: "orbitCascade_"+win.screenName
        function landed(workspace: string): void { win.orbitLand(workspace) }
    }
    // Recover if the shell restarts while the overlay is up.
    Timer { id: orbitGuard; interval: 1100; onTriggered: win.orbitLand(win.orbitPending) }
    SequentialAnimation {
        id: orbitWave
        PauseAnimation { duration: 50 }
        NumberAnimation { target: win; property: "orbitTime"; from: 0; to: 600; duration: 600; easing.type: Easing.Linear }
    }

    // Bottom is the desktop. DWC_LAYER=overlay is a debugging aid: it draws the
    // widgets above every window (still click-through) so they can be screenshotted.
    WlrLayershell.layer: Quickshell.env("DWC_LAYER") === "overlay" ? WlrLayer.Overlay : WlrLayer.Bottom
    WlrLayershell.namespace: "desktop-widget-control"
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; left: true; right: true; bottom: true }
    color: "transparent"
    visible: DwcStore.shown || DwcStore.editing

    readonly property string screenName: screen ? screen.name : ""

    // Ids of the widgets on this screen, and the pixel rects of the
    // interactive ones. Kept as plain properties updated only when they
    // change, so moving one widget does not rebuild the others.
    property var ids: []
    property var rects: []

    function sync() {
        var mine = [];
        var hot = [];
        for (var i = 0; i < DwcStore.order.length; i++) {
            var id = DwcStore.order[i];
            if (DwcStore.screenOf(id) !== win.screenName)
                continue;
            mine.push(id);
            var r = DwcStore.items[id];
            if (!r)
                continue;     // removed a moment ago; `order` catches up in the next change
            var m = Modules.byType(r.type);
            if (m && (m.interactive || (r.st?.tap && r.st.tap!=="native")) && r.st?.tap!=="disabled") {
                var p = Layout.preset(r.size);
                var c = DwcStore.cell;
                hot.push({ key:id, x: r.x * c, y: r.y * c, w: p.w * c, h: p.h * c });
            }
        }
        if (mine.join(",") !== win.ids.join(","))
            win.ids = mine;
        if (JSON.stringify(hot) !== JSON.stringify(win.rects))
            win.rects = hot;
    }

    // The surface has no size until the compositor has configured it, so
    // until then the output's own size stands in for it.
    function report() {
        var w = win.width > 0 ? win.width : (win.screen ? win.screen.width : 0);
        var h = win.height > 0 ? win.height : (win.screen ? win.screen.height : 0);
        DwcStore.setScreen(win.screenName, w, h);
    }

    Component.onCompleted: {
        win.sync();
        win.report();
    }

    Connections {
        target: DwcStore
        function onItemsChanged() { win.sync() }
        function onOrderChanged() { win.sync() }
        function onCellChanged() { win.sync() }
    }

    onWidthChanged: win.report()
    onHeightChanged: win.report()

    readonly property var orbitHits: orbitTime>0 && !DwcStore.orbitLocked ? rects.filter(r=>!DwcStore.sleeping[r.key]) : []
    mask: Region {
        DwcMaskRegion { r: win.orbitHits[0] || null }
        DwcMaskRegion { r: win.orbitHits[1] || null }
        DwcMaskRegion { r: win.orbitHits[2] || null }
        DwcMaskRegion { r: win.orbitHits[3] || null }
        DwcMaskRegion { r: win.orbitHits[4] || null }
        DwcMaskRegion { r: win.orbitHits[5] || null }
        DwcMaskRegion { r: win.orbitHits[6] || null }
        DwcMaskRegion { r: win.orbitHits[7] || null }
        DwcMaskRegion { r: win.orbitHits[8] || null }
        DwcMaskRegion { r: win.orbitHits[9] || null }
        DwcMaskRegion { r: win.orbitHits[10] || null }
        DwcMaskRegion { r: win.orbitHits[11] || null }
        DwcMaskRegion { r: win.orbitHits[12] || null }
        DwcMaskRegion { r: win.orbitHits[13] || null }
        DwcMaskRegion { r: win.orbitHits[14] || null }
        DwcMaskRegion { r: win.orbitHits[15] || null }
        DwcMaskRegion { r: win.orbitHits[16] || null }
        DwcMaskRegion { r: win.orbitHits[17] || null }
        DwcMaskRegion { r: win.orbitHits[18] || null }
        DwcMaskRegion { r: win.orbitHits[19] || null }
        DwcMaskRegion { r: win.orbitHits[20] || null }
        DwcMaskRegion { r: win.orbitHits[21] || null }
        DwcMaskRegion { r: win.orbitHits[22] || null }
        DwcMaskRegion { r: win.orbitHits[23] || null }
        DwcMaskRegion { r: win.orbitHits[24] || null }
        DwcMaskRegion { r: win.orbitHits[25] || null }
        DwcMaskRegion { r: win.orbitHits[26] || null }
        DwcMaskRegion { r: win.orbitHits[27] || null }
        DwcMaskRegion { r: win.orbitHits[28] || null }
        DwcMaskRegion { r: win.orbitHits[29] || null }
        DwcMaskRegion { r: win.orbitHits[30] || null }
        DwcMaskRegion { r: win.orbitHits[31] || null }
        DwcMaskRegion { r: win.orbitHits[32] || null }
        DwcMaskRegion { r: win.orbitHits[33] || null }
        DwcMaskRegion { r: win.orbitHits[34] || null }
        DwcMaskRegion { r: win.orbitHits[35] || null }
        DwcMaskRegion { r: win.orbitHits[36] || null }
        DwcMaskRegion { r: win.orbitHits[37] || null }
        DwcMaskRegion { r: win.orbitHits[38] || null }
        DwcMaskRegion { r: win.orbitHits[39] || null }
        DwcMaskRegion { r: win.orbitHits[40] || null }
        DwcMaskRegion { r: win.orbitHits[41] || null }
        DwcMaskRegion { r: win.orbitHits[42] || null }
        DwcMaskRegion { r: win.orbitHits[43] || null }
        DwcMaskRegion { r: win.orbitHits[44] || null }
        DwcMaskRegion { r: win.orbitHits[45] || null }
        DwcMaskRegion { r: win.orbitHits[46] || null }
        DwcMaskRegion { r: win.orbitHits[47] || null }
        DwcMaskRegion { r: win.orbitHits[48] || null }
        DwcMaskRegion { r: win.orbitHits[49] || null }
        DwcMaskRegion { r: win.orbitHits[50] || null }
        DwcMaskRegion { r: win.orbitHits[51] || null }
        DwcMaskRegion { r: win.orbitHits[52] || null }
        DwcMaskRegion { r: win.orbitHits[53] || null }
        DwcMaskRegion { r: win.orbitHits[54] || null }
        DwcMaskRegion { r: win.orbitHits[55] || null }
        DwcMaskRegion { r: win.orbitHits[56] || null }
        DwcMaskRegion { r: win.orbitHits[57] || null }
        DwcMaskRegion { r: win.orbitHits[58] || null }
        DwcMaskRegion { r: win.orbitHits[59] || null }
        DwcMaskRegion { r: win.orbitHits[60] || null }
        DwcMaskRegion { r: win.orbitHits[61] || null }
        DwcMaskRegion { r: win.orbitHits[62] || null }
        DwcMaskRegion { r: win.orbitHits[63] || null }
    }

    Repeater {
        model: win.ids
        delegate: DwcFrame {
            required property string modelData
            wid: modelData

            id: tile
            readonly property real delayMs: win.orbitDelay(tile.rec?.y)
            readonly property real phase: tile.frozen ? 1 : Math.min(1,Math.max(0,(win.orbitTime-delayMs)/380))
            readonly property real fadeIn: Math.min(1,phase/0.54)
            readonly property real spring: Math.pow(1-phase,3)*Math.cos(2.43*Math.PI*phase)
            opacity: fadeIn*fadeIn*(3-2*fadeIn)
            scale: 1-0.10*spring
            transform: Translate { y: tile.spring*Math.min(46,tile.height*0.20) }
        }
    }
}
