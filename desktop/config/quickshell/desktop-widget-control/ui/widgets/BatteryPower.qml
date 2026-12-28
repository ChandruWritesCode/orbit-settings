import QtQuick
import ".."
import "../controls"

DwcWidget {
    id: root
    readonly property bool demo: preview || !wid
    readonly property var sample: demo ? ({ pct: 67, watts: 6.38, mode: "use" }) : DwcData.battery
    readonly property color accent: sample.mode === "use" && sample.pct <= 20 ? DwcTheme.danger : tone("color")
    readonly property real u: Math.max(1, Math.min(height, width / 2.12))
    readonly property real edge: Math.round(u * 0.036)
    DwcNeed { source: "battery"; interval: 4000; enabled: !root.demo && !root.orbitIdle && !DwcStore.orbitLocked }

    Item {anchors.fill:parent;visible:!DwcStore.materialLayout
    Row {
        x: root.edge
        y: root.edge
        spacing: root.u * 0.052
        Rectangle {
            height: root.u * 0.207; width: height; radius: height / 2
            color: DwcTheme.alpha(root.accent, 0.16)
            DIcon { anchors.centerIn: parent; name: "cellPower"; size: parent.height * 0.65; color: root.accent }
        }
        DText {
            anchors.verticalCenter: parent.verticalCenter
            text: Str.t("battery.name")
            font.pixelSize: Math.round(root.u * 0.105)
            font.weight: Font.DemiBold
        }
    }
    DText {
        anchors { right: parent.right; rightMargin: root.edge }
        y: root.edge
        height: root.u * 0.207
        width: root.width * 0.51
        horizontalAlignment: Text.AlignRight
        color: DwcTheme.sub
        text: Str.t("battery." + root.sample.mode)
        font.pixelSize: Math.round(root.u * 0.082)
        font.weight: Font.Medium
        fontSizeMode: Text.HorizontalFit
        minimumPixelSize: 8
    }
    DText {
        id: amount
        anchors { left: parent.left; leftMargin: root.edge; verticalCenter: parent.verticalCenter }
        width: parent.width * 0.46
        text: root.sample.pct < 0 ? "—" : root.sample.pct + "%"
        face: "display"
        font.pixelSize: Math.round(root.u * 0.345)
        font.weight: Font.DemiBold
        color: DwcTheme.fg
        fontSizeMode: Text.HorizontalFit
        minimumPixelSize: 10
    }
    Rectangle {
        anchors { right: parent.right; rightMargin: root.edge; verticalCenter: parent.verticalCenter }
        height: root.u * 0.294
        width: Math.min(root.width * 0.48, watts.implicitWidth + root.u * 0.36)
        radius: height / 2
        color: DwcTheme.alpha(root.accent, 0.145)
        DIcon {
            anchors { left: parent.left; leftMargin: root.u * 0.075; verticalCenter: parent.verticalCenter }
            name: "cellBolt"
            color: root.accent
            filled: true
            size: root.u * 0.159
        }
        DText {
            id: watts
            anchors { left: parent.left; leftMargin: root.u * 0.254; right: parent.right; rightMargin: root.u * 0.095; verticalCenter: parent.verticalCenter }
            text: root.sample.watts < 0 ? "— W" : root.sample.watts.toFixed(2) + " W"
            font.pixelSize: Math.round(root.u * 0.118)
            fontSizeMode: Text.HorizontalFit
            minimumPixelSize: 8
            font.weight: Font.DemiBold
            color: DwcTheme.mix(root.accent, DwcTheme.fg, 0.68)
        }
    }
    Item {
        id: meter
        Rectangle {
            anchors.fill: parent; radius: height / 2
            color: DwcTheme.alpha(root.accent, 0.18)
        }
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: root.edge }
        height: root.u * 0.079
        readonly property real fill: width * Math.max(0, root.sample.pct) / 100
        Rectangle {
            height: parent.height; width: Math.min(meter.width, meter.fill)
            radius: Math.min(width, height) / 2
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: root.accent }
                GradientStop { position: 1; color: DwcTheme.mix(root.accent, DwcTheme.fg, 0.70) }
            }
        }
        Repeater {
            model: 3
            Rectangle {
                required property int index
                x: Math.round(meter.width * (index+1)/4); width: 2; height: meter.height
                color: DwcTheme.alpha(DwcTheme.card, 0.55)
            }
        }

    }
    }
    Item {
        id:power
        anchors.fill:parent
        visible:DwcStore.materialLayout
        readonly property color fillTone:DwcTheme.mix(root.accent,DwcTheme.fg,.40)
        readonly property color ink:DwcTheme.mix(DwcTheme.card,root.accent,.91)
        Rectangle {
            id:gauge
            width:Math.min(parent.width*.53,parent.height*1.19)
            height:width*.553
            x:(parent.width-width)*.5-width*.035
            y:(parent.height-height)*.5
            radius:height*.32
            color:DwcTheme.mix(power.fillTone,power.ink,.61)
            Rectangle {
                width:gauge.width*Math.max(0,Math.min(100,root.sample.pct))/100
                height:gauge.height;radius:Math.min(width*.5,gauge.radius)
                color:power.fillTone
                Behavior on width {enabled:!root.orbitIdle && !root.preview;NumberAnimation{duration:240;easing.type:Easing.OutCubic}}
            }
            DText {
                anchors.centerIn:parent;face:"display";font.pixelSize:parent.height*.67
                font.weight:Font.Bold;color:power.ink
                text:root.sample.pct<0?"–":String(root.sample.pct)
            }
            Rectangle {
                anchors.left:parent.right;anchors.leftMargin:parent.width*.032
                anchors.verticalCenter:parent.verticalCenter
                width:parent.width*.05;height:parent.height*.42;radius:width*.5;color:gauge.color
            }
        }
        DText {
            anchors.top:gauge.bottom;anchors.topMargin:root.u*.04;anchors.horizontalCenter:parent.horizontalCenter
            text:Str.t("battery."+root.sample.mode)+"   ·   "+(root.sample.watts<0?"—":root.sample.watts.toFixed(2))+" W"
            color:DwcTheme.fg;font.pixelSize:Math.max(9,root.u*.08);font.weight:Font.Medium
        }
    }
}
