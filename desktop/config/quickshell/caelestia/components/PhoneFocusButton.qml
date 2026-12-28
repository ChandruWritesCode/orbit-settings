import QtQuick
import Caelestia.Config
import qs.services

Rectangle {
    id: pill
    required property var link
    property bool compact: false
    readonly property bool engaged: !!link?.dataSet?.focusBus
    readonly property var match: {
        if (!link?.active) return null
        const chosen = link.player
        if (!engaged && link.phone.online && chosen?.playing && chosen.controls.includes("louder"))
            return {path:link.phone.path, bus:chosen.bus, level:chosen.volume}
        for (const d of [link.phone, ...link.phones]) {
            if (!d.online) continue
            const m = d.players.find(x => engaged ? x.bus === link.dataSet.focusBus :
                x.playing && x.controls.includes("louder"))
            if (m) return {path:d.path, bus:m.bus, level:m.volume}
        }
        return null
    }
    visible: engaged || !!match
    enabled: visible && !link.focusBusy
    implicitHeight: 36
    implicitWidth: Math.min(parent?.width > 0 ? parent.width : 320, caption.implicitWidth + 48)
    activeFocusOnTab: enabled
    border.width: activeFocus ? 2 : 0
    border.color: ink
    Keys.onSpacePressed: if (enabled) link.toggleFocus(match)
    Keys.onReturnPressed: if (enabled) link.toggleFocus(match)
    radius: height/2
    color: engaged ? Colours.palette.m3primary : Colours.palette.m3secondaryContainer
    readonly property color ink: engaged ? Colours.palette.m3onPrimary : Colours.palette.m3onSecondaryContainer
    opacity: !enabled ? .65 : mouse.containsMouse ? .89 : 1
    Behavior on opacity { NumberAnimation { duration: 100 } }
    Row {
        id: row
        anchors.centerIn: parent
        spacing: 6
        Rectangle {
            anchors.verticalCenter: parent.verticalCenter
            width: 14
            height: 20
            radius: 4
            color: "transparent"
            border.width: 2
            border.color: pill.ink
            Rectangle {
                anchors.horizontalCenter: parent.horizontalCenter
                y: 15
                width: 4
                height: 2
                radius: 1
                color: pill.ink
            }
            Rectangle {
                visible: pill.engaged
                anchors.centerIn: parent
                width: 6
                height: 6
                radius: 3
                color: pill.ink
            }
        }
        StyledText {
            anchors.verticalCenter: parent.verticalCenter
            id: caption
            width: Math.max(0,Math.min(implicitWidth,pill.width-44))
            elide: Text.ElideRight
            text: (pill.compact ? (pill.engaged ? "On" : "Focus") : "Phone Audio Focus") +
                (pill.engaged && pill.match ? "  " + pill.match.level + "%" : "")
            color: pill.ink
            font.pixelSize: pill.compact ? 12 : 14
        }
    }
    Accessible.role: Accessible.CheckBox
    Accessible.name: "Phone Audio Focus"
    Accessible.description: "Mute laptop output and send volume keys to the phone"
    Accessible.checked: engaged
    Accessible.onPressAction: if (enabled) link.toggleFocus(match)
    MouseArea {
        id: mouse
        anchors.fill: parent
        cursorShape: Qt.PointingHandCursor
        hoverEnabled: true
        onClicked: pill.link.toggleFocus(pill.match)
    }
}
