import QtQuick
import ".."
import "../controls"
import "../js/Dates.js" as Dates

// A month grid. Large: the whole card; medium: today's date on the left and a
// compact grid on the right.
DwcWidget {
    id: root
    // Keep the previous tick while another card owns the shared clock.
    property date orbitNow: new Date()
    readonly property var orbitTick: root.orbitIdle ? null : DwcData.now
    onOrbitTickChanged: if (orbitTick) orbitNow=orbitTick

    DwcNeed { source: "clock"; interval: 60000; enabled: !root.orbitIdle }

    readonly property bool mondayFirst: root.opt("firstDay", "mon") === "mon"
    readonly property bool weeks: root.opt("weeks", false)
    readonly property bool wide: !root.small && root.rows < 8     // medium: side panel + grid

    readonly property int year: root.orbitNow.getFullYear()
    readonly property int month: root.orbitNow.getMonth()
    readonly property int today: root.orbitNow.getDate()


    // 42 cells: { n, inMonth, isToday }
    readonly property var cells: {
        var first = new Date(root.year, root.month, 1);
        var offset = root.mondayFirst ? (first.getDay() + 6) % 7 : first.getDay();
        var out = [];
        for (var i = 0; i < 42; i++) {
            var d = new Date(root.year, root.month, 1 - offset + i);
            out.push({ n: d.getDate(), inMonth: d.getMonth() === root.month,
                       isToday: d.getMonth() === root.month && d.getDate() === root.today,
                       week: Dates.isoWeek(d) });
        }
        return out;
    }

    // Weekday initials in the chosen language, starting on the configured day.
    readonly property var heads: {
        var out = [];
        for (var i = 0; i < 7; i++) {
            var day = (root.mondayFirst ? i + 1 : i) % 7;
            out.push(Str.locale.dayName(day, Locale.NarrowFormat).toUpperCase());
        }
        return out;
    }

    readonly property int cols: root.weeks ? 8 : 7
    readonly property real gridX: root.wide ? Math.round(root.width * 0.4) : 0
    readonly property real gridW: root.width - gridX
    readonly property real headH: root.wide ? 0 : Math.round(root.height * 0.105)
    readonly property real gridH: root.height - headH
    readonly property real cw: gridW / cols
    readonly property real ch: gridH / 7

    // ---- heading (large) / date panel (medium) ----
    DText {
        visible: !root.wide
        x: 0
        y: 0
        width: root.width
        height: root.headH
        face: "display"
        font.pixelSize: Math.round(root.headH * 0.78)
        font.weight: Font.DemiBold
        text: Str.fmt("MMMM yyyy", root.orbitNow)
    }

    Rectangle {
        visible: root.wide
        x: DwcStore.expressive ? 0 : root.gridX - 9; y: root.height * 0.06
        width: DwcStore.expressive ? root.gridX-15 : 1; height: root.height * 0.88
        radius: DwcStore.expressive ? Math.min(width,height)*.34 : 0
        color: DwcStore.expressive ? DwcTheme.alpha(root.tone("color"),.16) : DwcTheme.line
    }
    Column {
        visible: root.wide
        x: 0
        width: root.gridX - 15
        anchors.verticalCenter: parent.verticalCenter
        spacing: root.height * 0.012
        DText {
            width: parent.width; horizontalAlignment:DwcStore.expressive ? Text.AlignHCenter : Text.AlignLeft; text: Str.fmt("dddd", root.orbitNow)
            color: root.tone("color"); font.weight: Font.DemiBold
            font.pixelSize: root.height * 0.099
            fontSizeMode: Text.HorizontalFit; minimumPixelSize: 10
        }
        DText {
            width: parent.width
            face: "display"
            font.pixelSize: Math.round(root.height * 0.345)
            font.weight: Font.DemiBold
            color: DwcTheme.fg
            horizontalAlignment:DwcStore.expressive ? Text.AlignHCenter : Text.AlignLeft
            text: root.today
        }
        DText {
            width: parent.width
            font.pixelSize: Math.round(root.height * 0.082)
            color: DwcTheme.muted
            horizontalAlignment:DwcStore.expressive ? Text.AlignHCenter : Text.AlignLeft
            text: Str.fmt("MMMM yyyy", root.orbitNow)
        }
    }

    // ---- grid ----
    Item {
        x: root.gridX
        y: root.headH
        width: root.gridW
        height: root.gridH

        Repeater {
            model: root.cols
            delegate: DText {
                required property int index
                readonly property int col: root.weeks ? index - 1 : index
                visible: col >= 0
                x: index * root.cw
                y: 0
                width: root.cw
                height: root.ch
                horizontalAlignment: Text.AlignHCenter
                face: "mono"
                font.pixelSize: Math.max(9, Math.min(12, Math.round(root.ch * 0.42)))
                color: DwcTheme.muted
                text: col >= 0 ? root.heads[col] : ""
            }
        }

        Repeater {
            model: root.cells
            delegate: Item {
                required property var modelData
                required property int index
                readonly property int row: Math.floor(index / 7)
                readonly property int col: index % 7 + (root.weeks ? 1 : 0)

                x: col * root.cw
                y: (row + 1) * root.ch
                width: root.cw
                height: root.ch

                Rectangle {
                    visible: modelData.isToday
                    anchors.centerIn: parent
                    width: Math.min(parent.width, parent.height) - 2
                    height: width
                    // a circle only reads as a marker in the looks that round everything
                    radius: root.family === "term" || root.family === "mono" ? 0 : width / 2
                    // mono and poster leave the number to carry the accent themselves
                    color: root.family === "mono" || root.family === "poster" ? "transparent" : root.tone("color")
                    border.width: root.family === "mono" ? 1 : 0
                    border.color: DwcTheme.alpha(DwcTheme.fg, 0.3)
                }
                // poster puts a rule under the number instead of a fill behind it
                Rectangle {
                    visible: root.family === "poster" && modelData.isToday
                    anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: parent.height * 0.1 }
                    width: Math.min(parent.width, parent.height) * 0.45
                    height: 2
                    color: root.tone("color")
                }
                DText {
                    anchors.fill: parent
                    horizontalAlignment: Text.AlignHCenter
                    face: "mono"
                    font.pixelSize: Math.max(10, Math.min(14, Math.round(root.ch * 0.46)))
                    // in the looks that drop the fill the number carries the colour itself
                    color: !modelData.isToday ? (modelData.inMonth ? DwcTheme.fg : DwcTheme.faint)
                        : root.family === "poster" ? root.tone("color")
                        : root.family === "mono" ? DwcTheme.fg
                        : DwcTheme.onAcc
                    text: modelData.n
                }
                // Week number at the start of each row.
                DText {
                    visible: root.weeks && index % 7 === 0
                    x: -root.cw
                    width: root.cw
                    height: parent.height
                    horizontalAlignment: Text.AlignHCenter
                    face: "mono"
                    font.pixelSize: Math.max(9, Math.min(11, Math.round(root.ch * 0.38)))
                    color: DwcTheme.muted
                    text: modelData.week
                }
            }
        }
    }
}
