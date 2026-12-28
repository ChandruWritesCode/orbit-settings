import QtQuick
import QtQuick.Layouts
import Caelestia.Config
import qs.services
import qs.components

Rectangle {
    id: strip
    required property PhoneLink link
    signal openPhone()
    signal dismiss()
    color: Qt.tint(Colours.tPalette.m3surfaceContainer, Qt.alpha(Colours.palette.m3primary,.095))
    border.color: Qt.alpha(Colours.palette.m3primary,.16)
    radius: Tokens.rounding.extraLarge
    implicitHeight: 64
    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: 18
        anchors.rightMargin: 12
        spacing: 12
        MaterialIcon { text:"smartphone"; color: Colours.palette.m3primary; fontStyle:Tokens.font.icon.medium }
        ColumnLayout {
            Layout.fillWidth:true
            spacing: 1
            StyledText { text:strip.link.phone.name; font.weight:Font.DemiBold; Layout.fillWidth:true; elide: Text.ElideRight }
            StyledText { text:strip.link.actionMessage || strip.link.feedback || strip.link.status; color:Colours.palette.m3onSurfaceVariant; font.pixelSize:13; Layout.fillWidth:true; elide:Text.ElideRight }
        }
        MaterialIcon { visible: strip.link.phone.level>=0; text:strip.link.phone.charging ? "battery_charging_full":"battery_full"; color:Colours.palette.m3primary }
        StyledText { visible: strip.link.phone.level>=0; text:strip.link.charge }
        PhoneButton { glyph:"sms"; tone:1; enabled:strip.link.can("sms"); onTapped:{strip.link.run("sms");strip.dismiss()} }
        PhoneButton { glyph:"upload_file"; tone:1; enabled:strip.link.can("share"); onTapped:{strip.link.run("share");strip.dismiss()} }
        PhoneButton { glyph:"screen_share"; label:"Mirror"; enabled:strip.link.can("mirror"); onTapped:strip.link.run("mirror") }
        PhoneButton { glyph:"chevron_right"; label:"Phone"; prominent:true; onTapped:strip.openPhone() }
    }
}
