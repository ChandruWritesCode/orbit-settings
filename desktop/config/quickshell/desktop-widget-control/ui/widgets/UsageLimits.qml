import QtQuick
import ".."
import "../controls"
import "../js/Usage.js" as Usage

// The 5-hour and weekly limits of Claude and Codex. Two looks: twin rings (the
// outer ring is the 5-hour window, the inner one the week) and LED dots.
// Codex comes from its own session logs; Claude from Claude Code's status line
// capture, or, when the option is on, from the usage endpoint. See
// DwcData (usage) and scripts/usage.sh for where the numbers come from.
DwcWidget {
    id: root

    readonly property string look: root.opt("look", "rings")
    readonly property string show: root.opt("show", "both")
    readonly property real warnAt: root.opt("warn", 90)
    readonly property bool api: root.opt("claudeApi", false)

    DwcNeed { orbitOwner:root; source: "usage"; interval: 30000; enabled: !root.orbitIdle }
    DwcNeed { orbitOwner:root; source: "usageApi"; interval: 300000; enabled: !root.orbitIdle && (root.api && root.show !== "codex") }

    readonly property int nowS: Math.max(DwcData.limitsTime, Math.floor(DwcData.now.getTime() / 1000))

    // One provider's numbers, ready to draw. A library thumbnail gets sample ones.
    function make(id) {
        var claude = id === "claude";
        var reading = root.preview
            ? { five: { pct: claude ? 63 : 40, resets: root.nowS + 7500 }, week: { pct: claude ? 72 : 18, resets: root.nowS + 250000 }, at: root.nowS, source: "sample" }
            : (claude ? DwcData.claudeUsage : DwcData.codexUsage);
        var five = reading ? Usage.settle(reading.five, root.nowS) : null;
        var week = reading ? Usage.settle(reading.week, root.nowS) : null;
        var note = "";
        if (!reading) {
            note = claude ? (root.api && DwcData.claudeApiNote === "expired" ? Str.t("usage.expired") : Str.t("usage.connect"))
                          : Str.t("usage.codexNone");
        }
        var age = reading && reading.source !== "api" ? Usage.ageMinutes(reading.at, root.nowS) : 0;
        return {
            id: id,
            title: claude ? "Claude" : "Codex",
            mark: claude ? "claude" : "openai",
            accent: root.tone(claude ? "color2" : "color"),
            five: five, week: week, note: note,
            resets: five && five.resets > 0 ? Usage.duration(Usage.remaining(five.resets, root.nowS)) : "",
            stale: age >= 30 ? Usage.duration(age * 60) : ""
        };
    }

    readonly property var panels: {
        var out = [];
        if (root.show !== "codex")
            out.push(root.make("claude"));
        if (root.show !== "claude")
            out.push(root.make("codex"));
        return out;
    }

    function fillColor(p, w) {
        return w && Usage.level(w.pct, root.warnAt) !== "ok" ? DwcTheme.danger : p.accent;
    }

    Loader {
        anchors.fill: parent
        anchors.rightMargin: refresh.visible && (root.show === "both" || root.look === "rings") ? refresh.height + 3 : 0
        sourceComponent: root.look === "led" ? (root.panels.length === 1 && !root.small ? usageSummary : ledLook) : ringsLook
    }
    Component {
        id: usageSummary
        Item {
            id: summary
            readonly property var p: root.panels[0] || ({})
            readonly property real u: Math.min(width / 2, height)
            Row {
                spacing: summary.u*.055
                DLogo { name: summary.p.mark || "openai"; size: summary.u*.17; color: summary.p.accent || DwcTheme.acc }
                DText { anchors.verticalCenter: parent.verticalCenter; text: summary.p.title || ""; face: "display"; font.pixelSize: summary.u*.11 }
            }
            Repeater {
                model: 2
                delegate: Item {
                    required property int index
                    readonly property var reading: index ? summary.p.week : summary.p.five
                    width: summary.width; y: summary.height*(.26+index*.286); height: summary.height*.216
                    DText { text: Str.t(parent.index ? "usage.week" : "usage.five"); font.pixelSize: summary.u*.087; color: DwcTheme.sub }
                    DText {
                        anchors.right: parent.right; face: "mono"; font.pixelSize: summary.u*.087
                        text: parent.reading ? Math.round(parent.reading.pct)+"%" : "—"
                    }
                    Rectangle {
                        anchors.bottom: parent.bottom
                        width: parent.width; height: summary.u*.054; radius: height/2
                        color: DwcTheme.alpha(DwcTheme.fg,.11)
                        Rectangle {
                            width: parent.width * (parent.parent.reading ? Math.min(1,Math.max(0,parent.parent.reading.pct/100)) : 0)
                            height: parent.height; radius: Math.min(width,height)/2
                            color: root.fillColor(summary.p, parent.parent.reading) || DwcTheme.acc
                            opacity: parent.parent.index ? .72 : 1
                        }
                    }
                }
            }
            DText {
                anchors.bottom: parent.bottom; width: parent.width; color: DwcTheme.sub
                font.pixelSize: summary.u*.074; fontSizeMode: Text.HorizontalFit; minimumPixelSize: 10
                text: summary.p.note || (summary.p.stale ? Str.t("usage.asOf")+" "+summary.p.stale+" "+Str.t("usage.ago")
                    : summary.p.resets ? Str.t("usage.resets")+" "+summary.p.resets : "")
            }
        }
    }

    Rectangle {
        id: refresh
        objectName: "codexRefresh"
        anchors { top: parent.top; right: parent.right }
        visible: root.show !== "claude" && !root.preview && !!root.wid
        z: 5
        height: Math.max(24, Math.round(root.height * 0.18))
        width: height + (hint.visible ? hint.implicitWidth + height * 0.24 : 0)
        radius: height / 2
        color: DwcTheme.mix(root.tone("color"), DwcTheme.card, hit.containsMouse ? 0.32 : DwcStore.expressive ? .23 : 0.13)
        readonly property bool awake: visible && !root.orbitIdle && !DwcStore.orbitLocked && !DwcStore.editing
        Connections {
            target: DwcData
            function onLimitsSerialChanged() { if (refresh.awake) shown.restart(); }
        }
        Timer { id: shown; interval: 2300 }
        onAwakeChanged: if (!awake) shown.stop()
        DText {
            id: hint
            visible: shown.running && !DwcData.checkingLimits
            anchors { left: parent.left; leftMargin: refresh.height * 0.35; verticalCenter: parent.verticalCenter }
            font.pixelSize: Math.max(10, Math.round(refresh.height * 0.4))
            text: DwcData.limitsResult === "fresh" ? Str.t("usage.updated")
                : DwcData.codexUsage ? Str.t("usage.cached") : Str.t("usage.unavailable")
        }
        DIcon {
            id: refreshIcon
            anchors { right: parent.right; rightMargin: refresh.height * 0.19; verticalCenter: parent.verticalCenter }
            size: refresh.height * 0.62
            name: shown.running && DwcData.limitsResult === "fresh" ? "check" : "reset"
            color: root.tone("color")
            NumberAnimation on rotation {
                from: 0; to: 360; duration: 850; loops: Animation.Infinite
                running: refresh.awake && DwcData.checkingLimits
                onRunningChanged: if (!running) refreshIcon.rotation = 0
            }
        }
        Accessible.role: Accessible.Button
        Accessible.name: Str.t("usage.refresh")
        Accessible.onPressAction: if (refresh.awake) DwcData.checkLimits()
        MouseArea {
            id: hit
            anchors.fill: parent
            enabled: refresh.awake && !DwcData.checkingLimits
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: DwcData.checkLimits()
        }
    }

    // ---- twin rings ---------------------------------------------------------
    Component {
        id: ringsLook
        Row {
            spacing: Math.round(root.height * 0.08)

            Repeater {
                model: root.panels
                delegate: Item {
                    id: panel
                    required property var modelData
                    required property int index
                    width: (parent.width - parent.spacing * (root.panels.length - 1)) / root.panels.length
                    height: parent.height

                    readonly property real ring: Math.min(panel.height, panel.width * 0.56)
                    readonly property real stroke: Math.max(5, ring * 0.095)

                    Item {
                        id: rings
                        width: panel.ring
                        height: panel.ring
                        anchors.verticalCenter: parent.verticalCenter

                        Repeater {
                            model: [
                                { r: (rings.width - panel.stroke) / 2, w: panel.modelData.five, dim: 1 },
                                { r: (rings.width - panel.stroke) / 2 - panel.stroke * 1.3, w: panel.modelData.week, dim: 0.55 }
                            ]
                            delegate: DRing {
                                required property var modelData
                                readonly property real sw: panel.stroke * (modelData.dim === 1 ? 1 : 0.78)
                                // the radius is the middle of the stroke, as the old hand-drawn rings had it
                                width: modelData.r * 2 + sw
                                height: width
                                anchors.centerIn: parent
                                stroke: sw
                                value: modelData.w ? modelData.w.pct / 100 : 0
                                color: modelData.w ? Qt.alpha(root.fillColor(panel.modelData, modelData.w), modelData.dim) : "transparent"
                                keepColor: modelData.w ? Usage.level(modelData.w.pct, root.warnAt) !== "ok" : false
                            }
                        }

                        DText {
                            anchors.centerIn: parent
                            face: "mono"
                            font.pixelSize: Math.round(rings.width * 0.24)
                            font.weight: Font.Medium
                            text: panel.modelData.five ? Math.round(panel.modelData.five.pct) : "–"
                        }
                    }

                    Column {
                        anchors { left: rings.right; leftMargin: Math.round(root.height * 0.07); right: parent.right; verticalCenter: parent.verticalCenter }
                        spacing: 2

                        Row {
                            spacing: 6
                            DLogo { name: panel.modelData.mark; size: Math.max(12, Math.round(root.height * 0.1)); color: panel.modelData.accent; anchors.verticalCenter: parent.verticalCenter }
                            DText {
                                face: "display"
                                font.pixelSize: Math.max(14, Math.round(root.height * 0.105))
                                font.weight: Font.DemiBold
                                text: panel.modelData.title
                            }
                        }
                        DText {
                            visible: panel.modelData.five !== null
                            width: parent.width
                            face: "mono"
                            font.pixelSize: Math.max(12, Math.round(root.height * 0.085))
                            color: DwcTheme.fg
                            text: Str.t("usage.five") + " " + (panel.modelData.five ? Math.round(panel.modelData.five.pct) : 0) + "%"
                        }
                        DText {
                            visible: panel.modelData.week !== null
                            width: parent.width
                            face: "mono"
                            font.pixelSize: Math.max(12, Math.round(root.height * 0.085))
                            color: panel.modelData.week && Usage.level(panel.modelData.week.pct, root.warnAt) !== "ok" ? DwcTheme.danger : DwcTheme.fg
                            text: Str.t("usage.week") + " " + (panel.modelData.week ? Math.round(panel.modelData.week.pct) : 0) + "%"
                        }
                        DText {
                            visible: text !== ""
                            width: parent.width
                            face: "mono"
                            font.pixelSize: Math.max(11, Math.round(root.height * 0.07))
                            color: DwcTheme.sub
                            wrapMode: Text.WordWrap
                            maximumLineCount: 3
                            text: panel.modelData.note !== "" ? panel.modelData.note
                                : panel.modelData.stale !== "" ? Str.t("usage.asOf") + " " + panel.modelData.stale + " " + Str.t("usage.ago")
                                : panel.modelData.resets !== "" ? Str.t("usage.resets") + " " + panel.modelData.resets : ""
                        }
                    }
                }
            }
        }
    }

    // ---- LED dots ---------------------------------------------------------------
    Component {
        id: ledLook
        Column {
            spacing: Math.round(root.height * 0.08)

            Repeater {
                model: root.panels
                delegate: Item {
                    id: row
                    required property var modelData
                    width: parent.width
                    height: (parent.height - parent.spacing * (root.panels.length - 1)) / root.panels.length

                    readonly property real numPx: Math.round(root.height * 0.245)
                    readonly property real small: Math.max(11, Math.round(root.height * 0.072))
                    readonly property color lit: row.modelData.accent
                    readonly property color off: DwcTheme.alpha(DwcTheme.fg, 0.13)

                    // the mark over the name; the column is as wide as the wider of the two
                    Column {
                        id: nameCol
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: 4
                        DLogo { name: row.modelData.mark; size: Math.max(18, Math.round(root.height * 0.17)); color: row.lit }
                        DText {
                            face: "mono"
                            font.pixelSize: row.small
                            font.weight: Font.Medium
                            font.letterSpacing: 0.6
                            color: DwcTheme.fg
                            text: row.modelData.title
                        }
                    }

                    // the dotted number is measured with its widest value so the bars never move
                    TextMetrics { id: widest; font: num.font; text: "100" }
                    DText {
                        id: num
                        anchors { left: nameCol.right; leftMargin: Math.round(root.height * 0.07); verticalCenter: parent.verticalCenter }
                        width: Math.ceil(widest.advanceWidth) + 2
                        horizontalAlignment: Text.AlignHCenter
                        face: "dots"
                        font.pixelSize: row.numPx
                        font.weight: Font.DemiBold
                        color: row.modelData.five ? root.fillColor(row.modelData, row.modelData.five) : DwcTheme.muted
                        text: row.modelData.five ? Math.round(row.modelData.five.pct) : "--"
                    }

                    Column {
                        anchors { left: num.right; leftMargin: Math.round(root.height * 0.07); right: parent.right; verticalCenter: parent.verticalCenter }
                        spacing: Math.round(root.height * 0.05)

                        Repeater {
                            model: [{ w: row.modelData.five, big: true }, { w: row.modelData.week, big: false }]
                            delegate: Row {
                                id: dots
                                required property var modelData
                                readonly property int n: 18
                                readonly property real gap: 2
                                readonly property real pitch: (parent.width - gap) / n
                                readonly property real d: Math.max(3, pitch - gap) * (modelData.big ? 1 : 0.68)
                                spacing: dots.pitch - dots.d
                                Repeater {
                                    model: dots.n
                                    delegate: Rectangle {
                                        required property int index
                                        width: dots.d; height: dots.d; radius: dots.d / 2
                                        color: dots.modelData.w && index < Math.ceil(dots.modelData.w.pct / 100 * dots.n - 0.001)
                                            ? root.fillColor(row.modelData, dots.modelData.w) : row.off
                                    }
                                }
                            }
                        }
                        DText {
                            width: parent.width
                            face: "mono"
                            font.pixelSize: row.small
                            fontSizeMode: Text.HorizontalFit
                            minimumPixelSize: 10
                            color: DwcTheme.sub
                            elide: Text.ElideRight
                            text: row.modelData.note !== "" ? row.modelData.note : row.detail(row.modelData)
                        }
                    }

                    // "5h 16% · wk 62% · resets in 4h 14m", or how old the numbers are
                    function detail(p) {
                        var parts = [];
                        if (p.five)
                            parts.push(Str.t("usage.five") + " " + Math.round(p.five.pct) + "%");
                        if (p.week)
                            parts.push(Str.t("usage.week") + " " + Math.round(p.week.pct) + "%");
                        parts.push(p.stale !== "" ? Str.t("usage.asOf") + " " + p.stale + " " + Str.t("usage.ago")
                                   : p.resets !== "" ? Str.t("usage.resets") + " " + p.resets : "");
                        return parts.filter(function (x) { return x !== ""; }).join(" · ");
                    }
                }
            }
        }
    }
}
