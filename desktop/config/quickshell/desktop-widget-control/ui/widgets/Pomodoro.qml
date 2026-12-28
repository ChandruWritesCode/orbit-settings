import QtQuick
import QtQuick.Shapes
import Quickshell
import ".."
import "../controls"

// A focus / break timer. Click the ring (or the button) to start and pause.
// It runs on a one-second timer only while it is actually counting down, and
// finishes by sending a desktop notification through `notify-send` if the
// option is on. State lives for the session; a reload starts it over.
DwcWidget {
    id: root

    readonly property int focusMin: root.opt("focus", 25)
    readonly property int restMin: root.opt("rest", 5)
    readonly property bool notify: root.opt("notify", true)

    property string phase: "focus"        // "focus" | "break"
    property bool running: false
    property real endAt: 0
    property int remain: root.focusMin * 60
    property int done: 0

    readonly property int total: (root.phase === "focus" ? root.focusMin : root.restMin) * 60
    readonly property real frac: root.total > 0 ? Math.max(0, Math.min(1, root.remain / root.total)) : 0
    readonly property bool live: !root.preview

    // A changed option applies straight away while the timer is sitting idle.
    onFocusMinChanged: if (!root.running && root.phase === "focus") root.remain = root.focusMin * 60
    onRestMinChanged: if (!root.running && root.phase === "break") root.remain = root.restMin * 60

    function toggle() {
        if (!root.live)
            return;
        if (root.running) {
            root.remain = Math.max(0, Math.round((root.endAt - Date.now()) / 1000));
            root.running = false;
        } else {
            root.endAt = Date.now() + root.remain * 1000;
            root.running = true;
        }
    }

    function reset() {
        root.running = false;
        root.phase = "focus";
        root.remain = root.focusMin * 60;
    }

    function finish() {
        root.running = false;
        var wasFocus = root.phase === "focus";
        if (wasFocus)
            root.done += 1;
        if (root.notify)
            Quickshell.execDetached(["notify-send", "-a", "Desktop Widget Control",
                                     wasFocus ? Str.t("w.pomoDone") : Str.t("w.pomoBreakDone")]);
        root.phase = wasFocus ? "break" : "focus";
        root.remain = (wasFocus ? root.restMin : root.focusMin) * 60;
    }

    Timer {
        // An active hidden session only needs its completion alarm.
        interval: root.orbitIdle ? Math.max(1,root.endAt-Date.now()) : 1000
        repeat: true
        running: root.running && !DwcData.paused
        onTriggered: {
            root.remain = Math.max(0, Math.ceil((root.endAt - Date.now()) / 1000));
            if (root.remain <= 0)
                root.finish();
        }
    }

    onOrbitIdleChanged: {
        if (!root.running || DwcData.paused) return;
        root.remain=Math.max(0,Math.ceil((root.endAt-Date.now())/1000));
        if (!root.remain) root.finish();
    }
    function clock(s) {
        var m = Math.floor(s / 60);
        var r = s % 60;
        return (m < 10 ? "0" : "") + m + ":" + (r < 10 ? "0" : "") + r;
    }

    readonly property real dia: Math.min(root.width, root.height)
    readonly property real stroke: Math.max(6, dia * 0.061)
    readonly property color ink: root.phase === "focus" ? root.tone("color") : DwcTheme.acc2

    Item {
        id: ring
        width: root.dia
        height: root.dia
        x: root.small ? (root.width - width) / 2 : 0
        y: (root.height - height) / 2

        Canvas {
            id: flower
            anchors.fill:parent
            visible:DwcStore.expressive
            property real progress: visible ? root.frac : 0
            property color tint: root.ink
            onProgressChanged: requestPaint()
            onTintChanged: requestPaint()
            onVisibleChanged: requestPaint()
            onWidthChanged: requestPaint()
            onPaint: {
                const c=getContext("2d"), r=width/2, tau=Math.PI*2
                c.clearRect(0,0,width,height)
                if(!visible || r<1)return
                c.save()
                c.translate(r,r)
                function petal(t){
                    const a=t*tau-Math.PI/2, d=r*(.9+.037*Math.cos(12*a))
                    c.lineTo(d*Math.cos(a),d*Math.sin(a))
                }
                c.beginPath()
                for(let i=0;i<=240;i++)petal(i/240)
                c.closePath()
                c.fillStyle=Qt.alpha(tint,.14)
                c.fill()
                c.lineWidth=r*.094
                c.lineCap="round"
                c.strokeStyle=Qt.alpha(tint,.19)
                c.stroke()
                c.beginPath()
                for(let i=0;i<=240;i++)petal(progress*i/240)
                c.strokeStyle=tint
                c.stroke()
                c.restore()
            }
        }
        Rectangle {
            visible:!DwcStore.expressive
            anchors.fill: parent
            anchors.margins: root.stroke * 1.48
            radius: width / 2
            color: DwcTheme.alpha(DwcTheme.fg, 0.028)
            border.width: 1
            border.color: DwcTheme.alpha(DwcTheme.fg, 0.065)
        }
        DRing {
            visible:!DwcStore.expressive
            anchors.fill: parent
            value: root.frac
            color: root.ink
            stroke: root.stroke
        }

        Column {
            anchors.centerIn: parent
            spacing: ring.height * 0.012
            DText {
                anchors.horizontalCenter: parent.horizontalCenter
                face: "mono"
                font.pixelSize: Math.round(ring.height * (DwcStore.expressive ? .218 : .195))
            font.weight: Font.DemiBold
                text: root.clock(root.remain)
            }
            DText {
                anchors.horizontalCenter: parent.horizontalCenter
                font.pixelSize: Math.max(10, Math.round(ring.height * 0.082))
                color: DwcTheme.sub
                text: root.phase === "focus" ? Str.t("w.focus") : Str.t("w.break")
            }
        }

        MouseArea {
            anchors.fill: parent
            enabled: root.live
            cursorShape: Qt.PointingHandCursor
            onClicked: root.toggle()
        }
    }

    Column {
        visible: !root.small
        anchors { left: ring.right; leftMargin: Math.round(root.height * 0.2); right: parent.right; verticalCenter: parent.verticalCenter }
        spacing: 8

        DText {
            width: parent.width
            face: "display"
            font.pixelSize: Math.max(13, Math.round(root.height * 0.15))
            font.weight: Font.DemiBold
            text: "Pomodoro"
        }
        DText {
            width: parent.width
            face: "mono"
            font.pixelSize: 11
            color: DwcTheme.muted
            text: root.done + " ✓"
        }
        Row {
            spacing: 8
            DButton {
                primary: true
                text: root.running ? Str.t("w.pause") : (root.remain < root.total ? Str.t("w.resume") : Str.t("w.start"))
                enabled: root.live
                onClicked: root.toggle()
            }
            DButton {
                icon: "reset"
                enabled: root.live
                onClicked: root.reset()
            }
        }
    }
}
