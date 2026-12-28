import QtQuick
import QtQuick.Effects
import QtQuick.Shapes
import Quickshell.Io
import Quickshell.Services.Mpris
import ".."
import "../controls"
import "../js/Cover.js" as Cover

// Whatever MPRIS player is running (Spotify, mpv, a browser tab…): cover,
// title, artist, progress and transport buttons. Small = cover with a title
// bar; medium = cover beside the text; large = cover on top.
//
// The visualizer is part of the card rather than a box on it: the progress bar
// itself becomes the live spectrum (played bars lit, the rest faint), and a
// soft spectrum can also rise behind the whole widget.
DwcWidget {
    id: root

    readonly property string pref: String(root.opt("player", "")).toLowerCase().trim()
    readonly property bool showArt: root.opt("art", true)
    readonly property bool showProgress: root.opt("progress", true)
    // "s", "m", "l" for the card; "w" (wide strip), "p" (pill) and "o" (oscilloscope)
    // need a card at least 12 cells long and fall back to the card below that.
    readonly property string look: root.opt("look", "card")
    readonly property string mode: root.small ? "s"
        : (root.cols >= 12 && root.look === "wide" ? "w"
        : (root.cols >= 12 && root.look === "pill" ? "p"
        : (root.cols >= 12 && root.look === "scope" ? "o" : (root.rows >= 8 ? "l" : "m"))))
    // The pill is a capsule: it asks the card for a fully rounded shape.
    cardRadius: root.mode === "p" ? 90 : -1

    // The player to show: the one that is playing, else the first that matches.
    readonly property var player: {
        if (root.orbitIdle) return null;
        var ps = Mpris.players.values;
        var best = null;
        for (var i = 0; i < ps.length; i++) {
            var p = ps[i];
            if (root.pref !== "" && String(p.identity).toLowerCase().indexOf(root.pref) < 0
                    && String(p.dbusName).toLowerCase().indexOf(root.pref) < 0)
                continue;
            if (p.isPlaying)
                return p;
            if (!best)
                best = p;
        }
        return best;
    }

    // A library thumbnail with nothing playing shows a made-up track instead of an empty box.
    readonly property bool fake: root.preview && !root.player
    readonly property bool has: root.player !== null || root.fake
    readonly property bool playing: root.player ? root.player.isPlaying : false
    readonly property string title: root.fake ? "Track title" : (root.player ? root.player.trackTitle : "")
    readonly property string artist: root.fake ? "Artist" : (root.player ? root.player.trackArtist : "")
    // Cover art is read from local files. A player-supplied http(s) URL would make the shell
    // fetch whatever address a track's metadata names, so only the few image hosts the common
    // players use are allowed (js/Cover.js), and they are downloaded by scripts/cover.sh into
    // the cache; the widget then shows that local file.
    readonly property string rawArt: root.player ? String(root.player.trackArtUrl) : ""
    readonly property bool localArt: root.rawArt.indexOf("file:///") === 0 && root.rawArt.length < 2048
    readonly property bool remoteArt: !root.localArt && Cover.allowed(root.rawArt)
    property string fetchedFor: ""        // the address the file below was downloaded from
    property string fetchedFile: ""
    property string asking: ""
    readonly property string coverScript: Qt.resolvedUrl("../scripts/cover.sh").toString().replace("file://", "")
    readonly property string artUrl: root.localArt ? root.rawArt
        : (root.remoteArt && root.fetchedFor === root.rawArt && root.fetchedFile !== "" ? "file://" + root.fetchedFile : "")

    // Only while a cover is wanted and something is on screen; once per track.
    function fetchCover() {
        if (root.preview || !root.remoteArt || !(root.showArt || root.mode === "s") || root.orbitIdle || coverProc.running || root.fetchedFor === root.rawArt)
            return;
        root.asking = root.rawArt;
        coverProc.command = ["sh", root.coverScript, root.rawArt];
        coverProc.running = true;
    }
    onOrbitIdleChanged: if (!root.orbitIdle) Qt.callLater(root.fetchCover)
    onRawArtChanged: root.fetchCover()
    onRemoteArtChanged: root.fetchCover()
    onShowArtChanged: root.fetchCover()
    Component.onCompleted: root.fetchCover()

    Process {
        id: coverProc
        stdout: StdioCollector {
            onStreamFinished: {
                var p = text.trim();
                // the script prints one absolute path, or nothing
                if (/^\/[^\n\0]+$/.test(p)) {
                    root.fetchedFile = p;
                    root.fetchedFor = root.asking;
                } else {
                    // refused or failed: remember the address so it is not asked for again until the track changes
                    root.fetchedFile = "";
                    root.fetchedFor = root.asking;
                }
                // the track changed while this ran
                if (root.asking !== root.rawArt)
                    root.fetchCover();
            }
        }
    }
    readonly property real length: root.player && root.player.lengthSupported ? root.player.length : 0
    readonly property real pos: root.player && root.player.positionSupported ? root.player.position : 0
    readonly property real frac: root.length > 0 ? Math.min(1, root.pos / root.length) : 0
    readonly property bool live: !root.preview

    // Visualizer: "wave" (the progress bar is the spectrum), "backdrop" (a soft
    // spectrum behind the card), "both" or "off". It needs cava; without it the
    // option is ignored and nothing extra runs. Older values ("bars"…) mean wave.
    readonly property string viz: {
        var v = root.opt("viz", "wave");
        return ["off", "wave", "backdrop", "both"].indexOf(v) >= 0 ? v : "wave";
    }
    readonly property bool vizAvailable: DwcData.cavaAvailable && root.has
    readonly property bool waveOn: root.vizAvailable && (root.viz === "wave" || root.viz === "both") && root.showProgress
    readonly property bool backdropOn: root.vizAvailable && (root.viz === "backdrop" || root.viz === "both")
    DwcNeed { source: "spectrum"; interval: 33; enabled: !root.orbitIdle && ((root.waveOn || root.backdropOn) && root.playing && root.live) }

    function mmss(s) {
        var t = Math.max(0, Math.round(s));
        var m = Math.floor(t / 60);
        var r = t % 60;
        return m + ":" + (r < 10 ? "0" : "") + r;
    }

    // `position` does not announce itself; nudge it once a second while playing.
    Timer {
        interval: 1000
        repeat: true
        running: root.playing && root.showProgress && root.live && !root.orbitIdle
        onTriggered: root.player.positionChanged()
    }

    Item { anchors.fill:parent;visible:!DwcStore.materialLayout
    // ---- behind everything: a soft spectrum rising from the bottom ----
    DSpectrum {
        visible: root.backdropOn
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
        height: Math.round(root.height * 0.62)
        values: DwcStore.materialLayout ? [] : DwcData.spectrum
        live: root.playing
        color: root.tone("color")
        barWidth: 7
        gap: 3
        z: -1
    }

    // ---- cover ----
    Item {
        id: art
        visible: root.has && (root.showArt || root.mode === "s") && root.mode !== "p" && root.mode !== "o"
        x: 0
        y: 0
        width: root.mode === "m" || root.mode === "w" ? root.height : root.width
        height: root.mode === "l" ? Math.round(root.height * 0.5) : root.height

        Rectangle {
            id: artMask
            anchors.fill: parent
            // soft corners; the dots look rounds a square cover into a disc; mono, terminal and poster are sharp
            radius: (["std","pixel","glass","oled"].indexOf(root.family)>=0) ? (root.pixelLook?Math.min(width,height)*.34:10) : (root.family === "dots" ? (width === height ? width / 2 : 14) : 0)
            layer.enabled: true
            visible: false
        }

        Item {
            id: artBody
            anchors.fill: parent
            layer.enabled: true
            layer.effect: MultiEffect {
                maskEnabled: true
                maskSource: artMask
                saturation: root.family === "mono" ? -1 : 0
            }

            Rectangle {
                anchors.fill: parent
                color: DwcTheme.alt
                DIcon {
                    anchors.centerIn: parent
                    name: "music"
                    size: Math.min(parent.width, parent.height) * 0.3
                    color: DwcTheme.muted
                }
            }
            Image {
                anchors.fill: parent
                source: DwcStore.materialLayout ? "" : root.artUrl
                asynchronous: true
                cache: false
                fillMode: Image.PreserveAspectCrop
                sourceSize: Qt.size(320, 320)
                visible: status === Image.Ready
            }
        }

        // Small: title bar over the bottom edge; the spectrum runs along its foot.
        Rectangle {
            visible: root.mode === "s"
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
            height: root.waveOn ? 52 : 38
            color: DwcTheme.alpha(DwcTheme.card, 0.9)

            Column {
                anchors { left: parent.left; leftMargin: 8; right: playBtn.left; rightMargin: 6; top: parent.top; topMargin: 5 }
                DText { width: parent.width; font.pixelSize: 11; font.weight: Font.DemiBold; text: root.title }
                DText { width: parent.width; font.pixelSize: 10; color: DwcTheme.muted; text: root.artist }
            }
            Rectangle {
                id: playBtn
                anchors { right: parent.right; rightMargin: 6; top: parent.top; topMargin: 6 }
                width: 26
                height: 26
                radius: 13
                color: root.tone("color")
                DIcon { anchors.centerIn: parent; name: root.playing ? "pause" : "play"; filled: true; size: 12; color: DwcTheme.onAcc }
                MouseArea {
                    anchors.fill: parent
                    enabled: root.live && root.player !== null
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.player.togglePlaying()
                }
            }
            DWaveProgress {
                visible: root.waveOn
                anchors { left: parent.left; right: parent.right; bottom: parent.bottom; leftMargin: 8; rightMargin: 8; bottomMargin: 5 }
                height: 12
                values: DwcStore.materialLayout ? [] : DwcData.spectrum
                live: root.playing
                progress: root.frac
                color: root.tone("color")
                barWidth: 2
                gap: 2
                minH: 2
            }
        }
    }

    // ---- text and controls (medium, large) ----
    Item {
        id: info
        visible: root.has && root.mode !== "s" && root.mode !== "w" && root.mode !== "p" && root.mode !== "o"
        x: root.mode === "m" ? (art.visible ? art.width + Math.round(root.height * 0.12) : 0) : 0
        y: root.mode === "l" ? art.height + 10 : 0
        width: root.width - x
        height: root.height - y

        Column {
            id: textCol
            width: parent.width
            spacing: 2
            DText {
                width: parent.width
                face: "display"
                font.pixelSize: root.mode === "l" ? 17 : 15
                font.weight: Font.DemiBold
                text: root.title
            }
            DText {
                width: parent.width
                font.pixelSize: 12
                color: DwcTheme.muted
                text: root.artist
            }
        }

        Item {
            id: bottom
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
            height: progress.height + 6 + controls.height

            Item {
                id: progress
                visible: root.showProgress
                width: parent.width
                height: !visible ? 0 : (root.waveOn ? (root.mode === "l" ? 44 : 26) : (root.mode === "l" ? 28 : 10))

                // the plain thin bar, when the spectrum is off
                Rectangle {
                    id: bar
                    visible: !root.waveOn
                    anchors { left: parent.left; right: parent.right; top: parent.top; topMargin: 3 }
                    height: 3
                    radius: 2
                    color: DwcTheme.track
                    Rectangle {
                        width: parent.width * root.frac
                        height: parent.height
                        radius: 2
                        color: root.tone("color")
                    }
                }

                // the progress bar that is also the level meter
                DWaveProgress {
                    visible: root.waveOn
                    anchors { left: parent.left; right: parent.right; top: parent.top }
                    height: root.mode === "l" ? 28 : 24
                    values: DwcStore.materialLayout ? [] : DwcData.spectrum
                    live: root.playing
                    progress: root.frac
                    color: root.tone("color")
                    barWidth: 3
                    gap: 2
                    minH: 3
                }

                MouseArea {
                    anchors { left: parent.left; right: parent.right; top: parent.top }
                    height: root.waveOn ? (root.mode === "l" ? 28 : 24) : 14
                    enabled: root.live && root.player !== null && root.player.canSeek && root.length > 0
                    cursorShape: Qt.PointingHandCursor
                    onClicked: m => root.player.position = Math.max(0, Math.min(1, m.x / width)) * root.length
                }

                DText {
                    visible: root.mode === "l"
                    anchors { left: parent.left; bottom: parent.bottom }
                    face: "mono"
                    font.pixelSize: 10
                    color: DwcTheme.muted
                    text: root.mmss(root.pos)
                }
                DText {
                    visible: root.mode === "l"
                    anchors { right: parent.right; bottom: parent.bottom }
                    face: "mono"
                    font.pixelSize: 10
                    color: DwcTheme.muted
                    text: root.mmss(root.length)
                }
            }

            Row {
                id: controls
                anchors.bottom: parent.bottom
                x: root.mode === "l" ? (parent.width - width) / 2 : 0
                spacing: root.mode === "l" ? 22 : 14
                height: 34

                MouseArea {
                    width: 28; height: 34
                    enabled: root.live && root.player !== null && root.player.canGoPrevious
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.player.previous()
                    DIcon { anchors.centerIn: parent; name: "prev"; filled: true; size: 16; color: DwcTheme.fg }
                }
                Rectangle {
                    width: 34; height: 34; radius: 17
                    color: root.tone("color")
                    DIcon { anchors.centerIn: parent; name: root.playing ? "pause" : "play"; filled: true; size: 16; color: DwcTheme.onAcc }
                    MouseArea {
                        anchors.fill: parent
                        enabled: root.live && root.player !== null
                        cursorShape: Qt.PointingHandCursor
                        onClicked: root.player.togglePlaying()
                    }
                }
                MouseArea {
                    width: 28; height: 34
                    enabled: root.live && root.player !== null && root.player.canGoNext
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.player.next()
                    DIcon { anchors.centerIn: parent; name: "next"; filled: true; size: 16; color: DwcTheme.fg }
                }
            }
        }
    }

    // ---- wide strip: cover, text, a long progress bar that is the spectrum, transport ----
    Item {
        id: wide
        visible: root.has && root.mode === "w"
        x: art.visible ? art.width + 22 : 0
        width: root.width - x
        height: root.height

        Column {
            id: wText
            anchors { left: parent.left; verticalCenter: parent.verticalCenter }
            width: Math.min(250, parent.width * 0.3)
            spacing: 4
            DText {
                width: parent.width
                face: "display"
                font.pixelSize: 20
                font.weight: Font.DemiBold
                text: root.title
            }
            DText {
                width: parent.width
                font.pixelSize: 13
                color: DwcTheme.muted
                text: root.artist
            }
            DText {
                width: parent.width
                face: "mono"
                font.pixelSize: 11
                color: DwcTheme.faint
                text: root.mmss(root.pos) + " / " + root.mmss(root.length)
            }
        }

        Row {
            id: wControls
            anchors { right: parent.right; verticalCenter: parent.verticalCenter }
            spacing: 14

            MouseArea {
                anchors.verticalCenter: parent.verticalCenter
                width: 32; height: 44
                enabled: root.live && root.player !== null && root.player.canGoPrevious
                cursorShape: Qt.PointingHandCursor
                onClicked: root.player.previous()
                DIcon { anchors.centerIn: parent; name: "prev"; filled: true; size: 20; color: DwcTheme.fg }
            }
            Rectangle {
                anchors.verticalCenter: parent.verticalCenter
                width: 52; height: 52; radius: 26
                color: root.tone("color")
                DIcon { anchors.centerIn: parent; name: root.playing ? "pause" : "play"; filled: true; size: 22; color: DwcTheme.onAcc }
                MouseArea {
                    anchors.fill: parent
                    enabled: root.live && root.player !== null
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.player.togglePlaying()
                }
            }
            MouseArea {
                anchors.verticalCenter: parent.verticalCenter
                width: 32; height: 44
                enabled: root.live && root.player !== null && root.player.canGoNext
                cursorShape: Qt.PointingHandCursor
                onClicked: root.player.next()
                DIcon { anchors.centerIn: parent; name: "next"; filled: true; size: 20; color: DwcTheme.fg }
            }
        }

        // The progress bar, as long as the space allows; click to seek.
        Item {
            id: wTrack
            anchors { left: wText.right; leftMargin: 30; right: wControls.left; rightMargin: 30; verticalCenter: parent.verticalCenter }
            height: 60

            DWaveProgress {
                visible: root.waveOn
                anchors.fill: parent
                values: DwcStore.materialLayout ? [] : DwcData.spectrum
                live: root.playing
                progress: root.frac
                color: root.tone("color")
                barWidth: 3
                gap: 3
                minH: 4
            }
            Rectangle {
                visible: !root.waveOn
                anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter }
                height: 4
                radius: 2
                color: DwcTheme.track
                Rectangle {
                    width: parent.width * root.frac
                    height: parent.height
                    radius: 2
                    color: root.tone("color")
                }
            }
            MouseArea {
                anchors.fill: parent
                enabled: root.live && root.player !== null && root.player.canSeek && root.length > 0
                cursorShape: Qt.PointingHandCursor
                onClicked: m => root.player.position = Math.max(0, Math.min(1, m.x / width)) * root.length
            }
        }
    }

    // previous / play / next, for the pill and the oscilloscope
    component Transport: Row {
        property real scaleBy: 1
        spacing: 12 * scaleBy
        MouseArea {
            anchors.verticalCenter: parent.verticalCenter
            width: 28 * scaleBy; height: 40
            enabled: root.live && root.player !== null && root.player.canGoPrevious
            cursorShape: Qt.PointingHandCursor
            onClicked: root.player.previous()
            DIcon { anchors.centerIn: parent; name: "prev"; filled: true; size: 18 * scaleBy; color: DwcTheme.sub }
        }
        Rectangle {
            anchors.verticalCenter: parent.verticalCenter
            width: 50 * scaleBy; height: width; radius: width / 2
            color: root.tone("color")
            DIcon { anchors.centerIn: parent; name: root.playing ? "pause" : "play"; filled: true; size: 22 * scaleBy; color: DwcTheme.onAcc }
            MouseArea {
                anchors.fill: parent
                enabled: root.live && root.player !== null
                cursorShape: Qt.PointingHandCursor
                onClicked: root.player.togglePlaying()
            }
        }
        MouseArea {
            anchors.verticalCenter: parent.verticalCenter
            width: 28 * scaleBy; height: 40
            enabled: root.live && root.player !== null && root.player.canGoNext
            cursorShape: Qt.PointingHandCursor
            onClicked: root.player.next()
            DIcon { anchors.centerIn: parent; name: "next"; filled: true; size: 18 * scaleBy; color: DwcTheme.sub }
        }
    }

    // ---- pill: a round cover in a progress ring, the title, a little equaliser, transport ----
    Item {
        id: pillBox
        visible: root.has && root.mode === "p"
        anchors.fill: parent

        Item {
            id: pArt
            width: parent.height
            height: parent.height

            Shape {
                anchors.fill: parent
                preferredRendererType: Shape.CurveRenderer
                ShapePath {
                    strokeColor: DwcTheme.track
                    strokeWidth: 5
                    fillColor: "transparent"
                    PathAngleArc { centerX: pArt.width / 2; centerY: pArt.height / 2; radiusX: pArt.width / 2 - 4; radiusY: pArt.height / 2 - 4; startAngle: -90; sweepAngle: 359.9 }
                }
                ShapePath {
                    strokeColor: root.tone("color")
                    strokeWidth: 5
                    fillColor: "transparent"
                    capStyle: ShapePath.RoundCap
                    PathAngleArc { centerX: pArt.width / 2; centerY: pArt.height / 2; radiusX: pArt.width / 2 - 4; radiusY: pArt.height / 2 - 4; startAngle: -90; sweepAngle: Math.max(0.1, 359.9 * root.frac) }
                }
            }

            Rectangle {
                id: pMask
                anchors { fill: parent; margins: 13 }
                radius: width / 2
                layer.enabled: true
                visible: false
            }
            Item {
                anchors { fill: parent; margins: 13 }
                layer.enabled: true
                layer.effect: MultiEffect { maskEnabled: true; maskSource: pMask }
                Rectangle {
                    anchors.fill: parent
                    color: DwcTheme.alt
                    DIcon { anchors.centerIn: parent; name: "music"; size: parent.width * 0.3; color: DwcTheme.muted }
                }
                Image {
                    anchors.fill: parent
                    source: DwcStore.materialLayout ? "" : root.artUrl
                    asynchronous: true
                    cache: false
                    fillMode: Image.PreserveAspectCrop
                    sourceSize: Qt.size(240, 240)
                    visible: status === Image.Ready
                }
            }
        }

        Column {
            id: pText
            anchors { left: pArt.right; leftMargin: 22; verticalCenter: parent.verticalCenter }
            width: Math.min(240, parent.width * 0.3)
            spacing: 3
            DText { width: parent.width; face: "display"; font.pixelSize: 21; font.weight: Font.DemiBold; text: root.title }
            DText { width: parent.width; font.pixelSize: 14; color: DwcTheme.muted; text: root.artist }
            DText { width: parent.width; face: "mono"; font.pixelSize: 11; color: DwcTheme.faint; text: root.mmss(root.pos) + " / " + root.mmss(root.length) }
        }

        Transport {
            id: pControls
            anchors { right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter }
        }

        // the equaliser: only when cava is there, and only as wide as the room left
        DWaveProgress {
            visible: root.vizAvailable && root.viz !== "off"
            anchors { left: pText.right; leftMargin: 26; right: pControls.left; rightMargin: 26; verticalCenter: parent.verticalCenter }
            height: 56
            values: DwcStore.materialLayout ? [] : DwcData.spectrum
            live: root.playing
            progress: 1
            color: root.tone("color")
            barWidth: 3
            gap: 3
            minH: 4
        }
    }

    // ---- oscilloscope: mono readout, a live trace with a graticule, transport ----
    Item {
        id: scopeBox
        visible: root.has && root.mode === "o"
        anchors.fill: parent

        Column {
            id: oText
            anchors { left: parent.left; leftMargin: 4; verticalCenter: parent.verticalCenter }
            width: Math.min(220, parent.width * 0.36)
            spacing: 4
            DText { width: parent.width; face: "mono"; font.pixelSize: 10; font.letterSpacing: 2; color: root.tone("color"); opacity: 0.6; text: "NOW PLAYING" }
            DText { width: parent.width; face: "display"; font.pixelSize: 17; color: DwcTheme.fg; text: root.title }
            DText { width: parent.width; face: "mono"; font.pixelSize: 12; color: root.tone("color"); opacity: 0.75; text: root.artist }
            DText { width: parent.width; face: "mono"; font.pixelSize: 11; color: root.tone("color"); opacity: 0.55; topPadding: 10; text: root.mmss(root.pos) + " / " + root.mmss(root.length) }
        }

        Transport {
            id: oControls
            scaleBy: 0.9
            anchors { right: parent.right; rightMargin: 6; verticalCenter: parent.verticalCenter }
        }

        Item {
            id: trace
            anchors { left: oText.right; leftMargin: 12; right: oControls.left; rightMargin: 12; top: parent.top; bottom: parent.bottom; topMargin: 4; bottomMargin: 4 }

            // graticule: 8 × 4 divisions
            Repeater {
                model: 7
                delegate: Rectangle { required property int index; x: (index + 1) * trace.width / 8; width: 1; height: trace.height; color: DwcTheme.alpha(root.tone("color"), 0.1) }
            }
            Repeater {
                model: 3
                delegate: Rectangle { required property int index; y: (index + 1) * trace.height / 4; width: trace.width; height: 1; color: DwcTheme.alpha(root.tone("color"), index === 1 ? 0.28 : 0.1) }
            }

            // The trace runs through the spectrum's bands; with nothing playing it is a flat line.
            // The part already played is lit, the rest left as a faint echo.
            readonly property var points: {
                var n = 72;
                var v = DwcData.spectrum;
                var out = [];
                for (var i = 0; i < n; i++) {
                    var t = i / (n - 1);
                    var lvl = 0;
                    if (root.playing && v.length > 0) {
                        var f = t * (v.length - 1);
                        var a = Math.floor(f);
                        var b = Math.min(v.length - 1, a + 1);
                        lvl = v[a] + (v[b] - v[a]) * (f - a);
                    }
                    out.push(Qt.point(t * trace.width, trace.height / 2 + (i % 2 ? 1 : -1) * lvl * trace.height * 0.42));
                }
                return out;
            }

            Shape {
                anchors.fill: parent
                preferredRendererType: Shape.CurveRenderer
                ShapePath {
                    strokeColor: DwcTheme.alpha(root.tone("color"), 0.26)
                    strokeWidth: 1.6
                    fillColor: "transparent"
                    joinStyle: ShapePath.RoundJoin
                    PathPolyline { path: trace.points }
                }
            }
            Item {
                width: trace.width * root.frac
                height: trace.height
                clip: true
                Shape {
                    width: trace.width
                    height: trace.height
                    preferredRendererType: Shape.CurveRenderer
                    ShapePath {
                        strokeColor: root.tone("color")
                        strokeWidth: 2.2
                        fillColor: "transparent"
                        joinStyle: ShapePath.RoundJoin
                        PathPolyline { path: trace.points }
                    }
                }
            }
            MouseArea {
                anchors.fill: parent
                enabled: root.live && root.player !== null && root.player.canSeek && root.length > 0
                cursorShape: Qt.PointingHandCursor
                onClicked: m => root.player.position = Math.max(0, Math.min(1, m.x / width)) * root.length
            }
        }
    }

    // Idle media uses an album tile and a static, decorative waveform.
    Item {
        anchors.fill: parent; visible: !root.has
        id: idleMedia
        readonly property real side: Math.min(height*.74,width*.34)
        Rectangle {
            id: album
            anchors.verticalCenter: parent.verticalCenter
            width: idleMedia.side; height: width; radius: width*.23
            gradient: Gradient {
                GradientStop { position: 0; color: DwcTheme.alpha(root.tone("color"),.35) }
                GradientStop { position: 1; color: DwcTheme.alpha(root.tone("color"),.08) }
            }
            border.color: DwcTheme.lineStrong
            DIcon { anchors.centerIn: parent; name: "music"; size: parent.width*.54; color: DwcTheme.fg }
        }
        Column {
            anchors { left: album.right; leftMargin: idleMedia.side*.2; right: parent.right; verticalCenter: parent.verticalCenter }
            spacing: idleMedia.side*.13
            DText {
                width: parent.width; text: Str.t("w.noPlayer"); face: "display"
                font.pixelSize: Math.max(12, idleMedia.side*.15); fontSizeMode: Text.HorizontalFit; minimumPixelSize: 9
            }
            Row {
                width: parent.width; height: idleMedia.side*.27; spacing: width*.017
                Repeater {
                    model: [.22,.35,.67,.46,.2,.48,.93,.8,.32,.54,.27,.13,.36,.62,.47,.99,.61,.24,.52,.37,.22,.42,.32,.14]
                    delegate: Rectangle {
                        required property real modelData
                        width: parent.width*.025; height: parent.height*modelData
                        anchors.verticalCenter: parent.verticalCenter; radius: width/2
                        color: DwcTheme.alpha(root.tone("color"),.36)
                    }
                }
            }
        }
    }

    }
    Loader {
        active:DwcStore.materialLayout
        anchors.fill:parent
        sourceComponent:Component {
            Item {
                id:deck
                readonly property real u:Math.min(width/2,height)
                readonly property bool narrow:width<1.45*height
                readonly property color ice:DwcStore.expressive ? DwcTheme.mix(root.tone("color"),DwcTheme.fg,.8) : DwcTheme.mix(root.tone("color"),Qt.rgba(.83,.94,1,1),.28)
                readonly property real pad:u*.116
                readonly property bool activePlayer:root.live && !!root.player && !root.orbitIdle
                readonly property real baseY:height-u*(narrow ? .46 : .325)
                readonly property bool covered:cover.status===Image.Ready
                Rectangle {
                    id:cutout;anchors.fill:parent;radius:Math.min(width,height)*.17
                    visible:false;layer.enabled:deck.covered
                }
                Item {
                    anchors.fill:parent
                    layer.enabled:deck.covered
                    layer.effect:MultiEffect{maskEnabled:true;maskSource:cutout}
                    visible:deck.covered
                    Image {
                        id:cover;anchors.fill:parent;asynchronous:true
                        source:root.showArt?root.artUrl:""
                        sourceSize:Qt.size(Math.min(1000,Math.round(width*1.5)),Math.min(1000,Math.round(width*1.5)))
                        fillMode:Image.PreserveAspectCrop
                        opacity:root.pixelStyle.background===false?0:(root.pixelStyle.bgOpacity??.85)
                    }
                    Rectangle {
                        anchors.fill:parent
                        opacity:cover.opacity
                        gradient:Gradient {
                            orientation:Gradient.Horizontal
                            GradientStop{position:0;color:"#e8000000"}
                            GradientStop{position:.66;color:"#31000000"}
                            GradientStop{position:1;color:"#66000000"}
                        }
                    }
                    Rectangle {
                        anchors.fill:parent;opacity:cover.opacity
                        gradient:Gradient {
                            GradientStop{position:0;color:"#46000000"}
                            GradientStop{position:.34;color:"transparent"}
                            GradientStop{position:1;color:"#b7000000"}
                        }
                    }
                }
                Rectangle {
                    visible:!deck.covered
                    height:Math.min(parent.width*.61,parent.height*.82);width:height;radius:width/2
                    anchors.centerIn:parent;color:DwcTheme.alpha(deck.ice,.07)
                    Repeater {
                        model:4
                        Rectangle {
                            required property int index
                            anchors.centerIn:parent;width:parent.width*(.9-index*.17);height:width;radius:width/2
                            color:"transparent";border.width:1;border.color:DwcTheme.alpha(deck.ice,.19)
                        }
                    }
                    Rectangle{anchors.centerIn:parent;width:parent.width*.25;height:width;radius:width/2;color:DwcTheme.alpha(deck.ice,.22)}
                }
                DSpectrum {
                    visible:root.backdropOn
                    anchors.bottom:parent.bottom;anchors.bottomMargin:deck.u*.13
                    anchors.horizontalCenter:parent.horizontalCenter;width:parent.width*.8;height:parent.height*.48
                    values:live?DwcData.spectrum:[];live:visible && root.playing && !root.orbitIdle;color:deck.ice;opacity:.24
                }
                Rectangle{
                    x:deck.pad;y:deck.pad;height:deck.u*(deck.narrow ? .22 : .13);width:height;radius:height/2;color:deck.ice
                    DIcon{anchors.centerIn:parent;name:"music";size:parent.width*.69;color:"#17394b"}
                    DText{
                        x:parent.width*1.38;height:parent.height;width:deck.width-x-2*deck.pad-(mixBtn.visible?mixBtn.width:0)
                        text:root.player?root.player.identity:"";color:deck.ice;font.pixelSize:height*.59
                    }
                }
                MouseArea {
                    id:mixBtn
                    visible:!!root.player && root.player.shuffleSupported
                    enabled:visible && deck.activePlayer && root.player.canControl
                    anchors.right:parent.right;anchors.rightMargin:deck.pad*.55
                    y:deck.pad*.45;width:deck.u*(deck.narrow ? .34 : .24);height:width
                    cursorShape:Qt.PointingHandCursor
                    onClicked:root.player.shuffle=!root.player.shuffle
                    Rectangle {
                        anchors.fill:parent;radius:width*.4
                        color:root.player?.shuffle?deck.ice:DwcTheme.alpha(deck.ice,.12)
                        Canvas {
                            anchors.fill:parent
                            readonly property bool selected:!!root.player?.shuffle
                            onSelectedChanged:requestPaint()
                            onPaint:{
                                const c=getContext("2d");c.reset();c.scale(width/40,height/40)
                                c.strokeStyle=selected?"#203846":"#ffffff";c.lineWidth=1.8;c.lineCap="round"
                                c.beginPath();c.moveTo(10,13);c.bezierCurveTo(21,13,19,27,30,27)
                                c.moveTo(10,27);c.bezierCurveTo(21,27,19,13,30,13)
                                for(let y of [13,27]){c.moveTo(27,y-3);c.lineTo(30,y);c.lineTo(27,y+3)}
                                c.stroke()
                            }
                        }
                    }
                }
                Column {
                    x:deck.pad;anchors.verticalCenter:playChip.verticalCenter
                    width:playChip.x-x-deck.u*.05;spacing:deck.u*.014
                    DText {
                        width:parent.width;face:"display";font.weight:Font.DemiBold
                        font.pixelSize:deck.u*(deck.narrow ? .157 : .105);color:deck.covered?"white":DwcTheme.fg
                        text:root.title||root.artist||Str.t("w.noPlayer")
                    }
                    DText {width:parent.width;visible:!!text && !!root.title;text:root.artist;color:deck.covered?"#f1f4fb":DwcTheme.sub;font.pixelSize:deck.u*(deck.narrow ? .125 : .086)}
                }
                Rectangle {
                    id:playChip
                    anchors.right:parent.right;anchors.rightMargin:deck.pad
                    y:deck.baseY-deck.u*(deck.narrow ? .74 : .31)
                    height:deck.u*(deck.narrow ? .43 : .29);width:height*1.55;radius:height*.33
                    color:deck.ice;opacity:root.has?1:.53
                    scale:playPress.pressed ? .91 : 1
                    Behavior on scale{enabled:!root.orbitIdle;NumberAnimation{duration:120}}
                    DIcon{anchors.centerIn:parent;size:parent.height*.43;name:root.playing?"pause":"play";color:"#385c70";filled:true}
                    MouseArea{id:playPress;anchors.fill:parent;enabled:deck.activePlayer && root.player.canControl;cursorShape:Qt.PointingHandCursor;onClicked:root.player.togglePlaying()}
                }
                MouseArea {
                    id:back;x:deck.pad*.7;y:deck.baseY;width:deck.u*(deck.narrow ? .35 : .24);height:width
                    enabled:deck.activePlayer && root.player.canGoPrevious;cursorShape:Qt.PointingHandCursor;onClicked:root.player.previous()
                    DIcon{anchors.centerIn:parent;name:"prev";size:parent.width*.5;color:deck.covered?deck.ice:DwcTheme.fg;filled:true}
                }
                MouseArea {
                    id:nextTrack;anchors.right:parent.right;anchors.rightMargin:back.x;y:deck.baseY;width:back.width;height:width
                    enabled:deck.activePlayer && root.player.canGoNext;cursorShape:Qt.PointingHandCursor;onClicked:root.player.next()
                    DIcon{anchors.centerIn:parent;name:"next";size:parent.width*.5;color:deck.covered?deck.ice:DwcTheme.fg;filled:true}
                }
                Item {
                    id:rail;anchors.left:back.right;anchors.right:nextTrack.left;anchors.margins:4
                    y:deck.baseY;height:back.height;visible:root.showProgress
                    readonly property real fraction:root.fake ? .56 : Math.max(0,Math.min(1,root.frac))
                    Rectangle{width:parent.width;height:3;radius:2;anchors.verticalCenter:parent.verticalCenter;color:"#66ffffff"}
                    Canvas {
                        anchors.fill:parent
                        readonly property real progress:rail.fraction
                        readonly property bool wave:root.viz!=="off"
                        onWaveChanged:requestPaint()
                        onProgressChanged:if(!root.orbitIdle)requestPaint()
                        onVisibleChanged:if(visible)requestPaint()
                        onPaint:{
                            const c=getContext("2d")
                            c.clearRect(0,0,width,height)
                            c.lineWidth=3;c.strokeStyle="#d3efff";c.lineCap="round";c.beginPath();c.moveTo(0,height*.5)
                            for(let i=0;i<=width*progress;i+=1)c.lineTo(i,height*.5+(wave?Math.sin(i*.13)*height*.084:0))
                            c.stroke()
                        }
                    }
                    DWaveProgress {
                        anchors.centerIn:parent;width:parent.width;height:parent.height*.68
                        visible:root.waveOn && root.playing;live:visible && !root.orbitIdle
                        color:deck.ice;minH:0;values:live?DwcData.spectrum:[];progress:rail.fraction
                    }
                    Rectangle{x:Math.max(0,(parent.width-width)*rail.fraction);width:5;height:parent.height*.6;radius:3;anchors.verticalCenter:parent.verticalCenter;color:deck.ice}
                    MouseArea{anchors.fill:parent;enabled:deck.activePlayer && root.player.canSeek && root.length>0;cursorShape:Qt.PointingHandCursor
                        onClicked:m=>root.player.position=Math.max(0,Math.min(1,m.x/width))*root.length}
                }
            }
        }
    }
}
