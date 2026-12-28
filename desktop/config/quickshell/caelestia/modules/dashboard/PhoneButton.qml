import QtQuick
import QtQuick.Layouts
import Caelestia.Config
import qs.components
import qs.services

Rectangle {
    id: b
    property string glyph
    property string label
    readonly property bool hovered: hit.containsMouse
    property bool prominent: false
    signal tapped()
    implicitHeight: 42
    implicitWidth: Math.max(38, content.implicitWidth + (label ? 24 : 12))
    property int tone: 0
    readonly property var palette: Colours.palette
    readonly property color accent: tone === 1 ? palette.m3secondary :
        tone === 2 ? palette.m3tertiary : palette.m3primary
    readonly property color base: prominent ? palette.m3primary : tone === 3 ? palette.m3secondaryContainer :
        tone ? Qt.tint(palette.m3surfaceContainer,Qt.alpha(accent,.15)) : palette.m3surfaceContainerHigh
    readonly property color ink: prominent ? palette.m3onPrimary :
        tone === 3 ? palette.m3onSecondaryContainer : palette.m3onSurface
    radius: hit.pressed ? 11 : Math.min(height/2, prominent || !label ? 32 : 17)
    opacity: enabled ? 1 : 0.46
    scale: hit.pressed ? .965 : 1
    Behavior on scale { NumberAnimation { duration:115; easing.type:Easing.OutCubic } }
    Behavior on radius { NumberAnimation { duration:160; easing.type:Easing.OutCubic } }
    Behavior on color { ColorAnimation { duration:140 } }
    activeFocusOnTab: enabled
    Keys.onSpacePressed: tapped()
    Keys.onReturnPressed: tapped()
    border.width: activeFocus ? 2 : 0
    border.color: ink
    color: Qt.tint(base,Qt.alpha(ink,hit.pressed ? .16 : hit.containsMouse ? .09 : 0))
    RowLayout {
        id: content
        anchors.centerIn: parent
        width: Math.min(implicitWidth,Math.max(1,b.width - 12))
        spacing: 6
        MaterialIcon { text: b.glyph; color: b.tone===1 || b.tone===2 ? b.accent : b.ink; fill: b.prominent ? 1 : 0 }
        StyledText { visible: !!b.label; text: b.label; Layout.fillWidth:true; elide:Text.ElideRight; color: b.ink; font.pixelSize: 14; font.weight: Font.Medium }
    }
    Accessible.role: Accessible.Button
    Accessible.name: label || glyph
    Accessible.onPressAction: if (enabled) tapped()
    MouseArea {
        id: hit
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: b.enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
        onClicked: b.tapped()
    }
}
