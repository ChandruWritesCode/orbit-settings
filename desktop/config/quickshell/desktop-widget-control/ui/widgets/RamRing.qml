import QtQuick
import ".."
import "../controls"

// Memory use as a ring. Small: ring and percentage; bigger: the ring with
// used / total and swap beside it.
DwcWidget {
    id: root

    readonly property bool showSwap: root.opt("swap", true) && !root.small
    readonly property bool showLabel: root.opt("label", true)

    DwcNeed { orbitOwner:root; source: "mem"; interval: root.opt("interval", 2) * 1000; enabled: !root.orbitIdle }

    readonly property real dia: Math.min(root.width, root.height)
    readonly property real stroke: Math.max(6, dia * 0.061)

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
            property real progress: visible ? DwcData.memFrac : 0
            property color tint: root.tone("color")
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
                    const a=t*tau-Math.PI/2, d=r*(.9+.037*Math.cos(8*a))
                    c.lineTo(d*Math.cos(a),d*Math.sin(a))
                }
                c.beginPath()
                for(let i=0;i<=240;i++)petal(i/240)
                c.closePath()
                c.fillStyle=Qt.alpha(tint,.14)
                c.fill()
                c.clip()
                c.beginPath()
                const level=r*(1-2*progress)
                c.moveTo(-r,r)
                for(let i=0;i<=96;i++)c.lineTo(r*(i/48-1),level+r*.041*Math.sin(i*tau/27))
                c.lineTo(r,r)
                c.fillStyle=Qt.alpha(tint,.34)
                c.fill()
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
            value: DwcData.memFrac
            color: root.tone("color")
            stroke: root.stroke
        }

        Column {
            anchors.centerIn: parent
            spacing: ring.height * 0.012
            DText {
                anchors.horizontalCenter: parent.horizontalCenter
            face: "mono"
            font.pixelSize: Math.round(ring.height * (DwcStore.expressive ? .242 : .195))
            font.weight: Font.DemiBold
            text: Math.round(DwcData.memFrac * 100) + "%"
            }
            DText {
                anchors.horizontalCenter: parent.horizontalCenter
                visible: root.small && root.showLabel
                text: Str.t("w.memory")
                color: DwcTheme.sub
                font.pixelSize: Math.round(ring.height * 0.082)
            }
        }
    }

    Column {
        visible: !root.small
        anchors { left: ring.right; leftMargin: Math.round(root.height * 0.2); right: parent.right; verticalCenter: parent.verticalCenter }
        spacing: 3

        DText {
            visible: root.showLabel
            width: parent.width
            face: "display"
            font.pixelSize: Math.max(13, Math.round(root.height * 0.15))
            font.weight: Font.DemiBold
            text: Str.t("w.memory")
        }
        DText {
            width: parent.width
            face: "mono"
            font.pixelSize: Math.max(11, Math.round(root.height * 0.105))
            color: DwcTheme.sub
            text: DwcData.bytes(DwcData.memUsed, 1) + " / " + DwcData.bytes(DwcData.memTotal, 0)
        }
        DText {
            visible: root.showSwap && DwcData.swapTotal > 0
            width: parent.width
            face: "mono"
            font.pixelSize: Math.max(10, Math.round(root.height * 0.09))
            color: DwcTheme.muted
            text: Str.t("w.swap") + " " + DwcData.bytes(DwcData.swapUsed, 1)
        }
    }
}
