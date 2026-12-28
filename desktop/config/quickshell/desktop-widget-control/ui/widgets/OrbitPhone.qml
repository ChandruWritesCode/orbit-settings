import QtQuick
import ".."
import "../controls"

DwcWidget {
    id: card
    readonly property bool music: false
    readonly property bool live: !!wid && !preview && !orbitIdle && !DwcStore.orbitLocked
    DwcNeed { source:"phone"; enabled: card.live }
    readonly property color tint: tone("color")
    readonly property real unit: Math.min(height, width/1.84)
    readonly property var device: PhoneSource.phone
    readonly property var media: PhoneSource.player
    readonly property bool demo: preview || !wid
    readonly property string pct: demo ? "78%" : PhoneSource.charge
    readonly property int value: demo ? 78 : (music ? media.volume : device.level)
    readonly property string deviceName: demo ? "GSConnect" : device.name
    readonly property string heading: music ? (!demo && media.title || Str.t("phone.media")) : deviceName
    readonly property string detail: music ? (!demo && media.artist || deviceName)
         : demo ? "5G" : PhoneSource.feedback || (!device.path ? PhoneSource.status : !device.online ? Str.t("phone.off") :
           [device.charging ? Str.t("phone.power") : Str.t("phone.on"),device.network].filter(Boolean).join("  ·  "))
    readonly property var keys: music ? ["quieter","Previous","PlayPause","Next","louder"] :
           PhoneSource.optionsOpen ? ["quality","audio","dark","options"] : ["setup","mirror","usb","options"]
    readonly property var other: ["refresh",opt("shortcut","sms"),"ring","tcpOff","preferences"]
    readonly property var labels: ({mirror:Str.t("phone.mirror"),sms:Str.t("phone.sms"),
           share:Str.t("phone.send"),clipboardPush:Str.t("phone.push"),ring:Str.t("phone.ring"),
           preferences:Str.t("phone.prefs"),quieter:"−",louder:"+",
           setup:PhoneSource.confirmSetup ? "TCP 5555?" : "Hotspot",
           options:Str.t(PhoneSource.optionsOpen ? "phone.back" : "phone.options"),
           usb:Str.t("phone.usb"),tcpOff:Str.t("phone.tcpOff"),refresh:Str.t("phone.refresh"),
           quality:PhoneSource.quality,audio:Str.t(PhoneSource.mirrorState.audio?"phone.audio":"phone.mute"),
           dark:Str.t(PhoneSource.mirrorState.dark?"phone.dark":"phone.lit")})
    Column {
        anchors.verticalCenter: parent.verticalCenter
        width: parent.width
        spacing: card.unit*(card.music ? .065 : .042)
        Row {
            width: parent.width
            spacing: card.unit*.065
            Rectangle {
                width: card.unit*.27; height:width; radius:width*.31
                Rectangle {
                    anchors { bottom: parent.bottom; right: parent.right }
                    width: parent.width*.26; height: width; radius: width/2
                    border.width: 2; border.color: DwcTheme.card
                    color: card.demo || card.device.online ? card.tint : DwcTheme.muted
                }
                color:DwcTheme.alpha(card.tint,.15)
                DIcon { anchors.centerIn:parent; name:card.music?"music":"orbitPhone"; size:card.unit*.17; color:card.tint }
            }
            Column {
                width: parent.width - card.unit*.4 - amount.width
                DText { face:"display"; width:parent.width; height:card.unit*.16; text:card.heading; font.pixelSize:Math.round(card.unit*.105); font.weight:Font.DemiBold }
                DText { width:parent.width; height:card.unit*.165; text:card.detail; color:DwcTheme.sub; font.pixelSize:Math.round(card.unit*.075); wrapMode:Text.WordWrap; maximumLineCount:2 }
            }
            DText {
                id:amount
                height:card.unit*.27
                text:card.music ? (card.demo || card.media.bus ? card.value+"%" : "—") : card.pct
                color:card.tint
                face:"mono"
                font.pixelSize:card.unit*.16
            }
        }
        Rectangle {
            width:parent.width; height:card.unit*.031; radius:height/2
            color:DwcTheme.alpha(card.tint,.17)
            Rectangle { width:parent.width*Math.max(0,Math.min(card.value,100))/100; height:parent.height; radius:height/2; color:card.tint }
        }
        Repeater {
            model:card.music ? [card.keys] : [card.keys,card.other]
            delegate:Row {
            id:buttonRow
            required property int index
            required property var modelData
            width:card.width
            spacing:card.unit*.035
            Repeater {
                model:buttonRow.modelData
                delegate:Rectangle {
                    id:keyButton
                    required property string modelData
                    readonly property bool highlight: modelData==="mirror" || modelData==="PlayPause"
                    readonly property bool allowed: card.demo || PhoneSource.can(modelData)
                    width:(card.width-(buttonRow.modelData.length-1)*card.unit*.035)/buttonRow.modelData.length
                    height:card.unit*(card.music ? .235 : .215)
                    radius: DwcStore.expressive ? height*.5 : height * (buttonRow.index === 0 ? .34 : .26)
                    border.width: DwcStore.expressive || highlight ? 0 : 1
                    border.color: DwcTheme.alpha(DwcTheme.fg, hit.containsMouse ? .26 : .095)
                    opacity:allowed ? 1 : .38
                    color: highlight ? card.tint : DwcTheme.alpha(buttonRow.index === 0 ? card.tint : DwcTheme.fg, hit.containsMouse ? .21 : (buttonRow.index === 0 ? .13 : .045))
                    DText {
                        anchors.centerIn:parent
                        width:parent.width*.94
                        horizontalAlignment:Text.AlignHCenter
                        color:keyButton.highlight ? DwcTheme.onAcc : DwcTheme.fg
                        text:card.labels[keyButton.modelData] || ""
                        font.pixelSize:Math.round(card.unit*(card.music ? .13 : .075))
                        fontSizeMode:Text.HorizontalFit
                        minimumPixelSize:9
                        font.weight:Font.DemiBold
                    }
                    DIcon {
                        anchors.centerIn:parent
                        visible:card.music && !card.labels[keyButton.modelData]
                        name:keyButton.modelData==="Next"?"next":keyButton.modelData==="Previous"?"prev":card.media.playing?"pause":"play"
                        color:keyButton.highlight ? DwcTheme.onAcc : DwcTheme.fg
                        filled:true
                        size:card.unit*.132
                    }
                    MouseArea {
                        id:hit
                        anchors.fill:parent
                        hoverEnabled:true
                        enabled:card.live && !DwcStore.editing && keyButton.allowed
                        cursorShape:enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
                        onClicked:PhoneSource.run(keyButton.modelData)
                    }
                }
            }
            }
        }
    }
}
