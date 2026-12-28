pragma ComponentBehavior: Bound
import QtQuick
import Quickshell.Io
import QtQuick.Layouts
import Quickshell
import Caelestia.Config
import qs.services
import qs.components

Item {
    id: page
    required property PhoneLink link
    required property ScreenState screenState
    readonly property var device: link.phone
    readonly property var media: link.player
    readonly property color accent: Colours.palette.m3primary
    readonly property color muted: Colours.palette.m3onSurfaceVariant
    readonly property int minutes: Math.round(device.seconds / 60)

    property bool networkOpen: false
    Binding {
        target: page.screenState
        property: "orbitWifiInput"
        value: true
        when: page.networkOpen && page.visible && page.screenState.dashboard
    }
    onVisibleChanged: if (!visible) { networkOpen=false; pin.clear() }
    onNetworkOpenChanged: if (!networkOpen) pin.clear()
    Connections {
        target: page.screenState
        function onDashboardChanged() {
            if (!page.screenState.dashboard) { page.networkOpen=false; pin.clear() }
        }
    }
    component Entry: Rectangle {
        property alias value: field.text
        property string hint
        property bool secret: false
        function clear() { field.clear() }
        Layout.fillWidth: true
        Layout.preferredWidth: 1
        implicitHeight: 40
        color: Colours.palette.m3surfaceContainerHigh
        radius: 14
        border.color: field.activeFocus ? page.accent : Qt.alpha(page.muted,0.3)
        StyledText {
            visible: !field.text
            anchors.left: parent.left
            anchors.leftMargin: 11
            anchors.verticalCenter: parent.verticalCenter
            color: page.muted
            font.pixelSize: 13
            text: parent.hint
        }
        TextInput {
            id: field
            anchors.fill: parent
            anchors.margins: 10
            clip: true
            verticalAlignment: TextInput.AlignVCenter
            font.pixelSize: 14
            color: Colours.palette.m3onSurface
            echoMode: parent.secret ? TextInput.Password : TextInput.Normal
            maximumLength: parent.secret ? 6 : 15
            inputMethodHints: Qt.ImhNoPredictiveText | Qt.ImhSensitiveData
        }
    }
    Process {
        id: wifiJob
        stdinEnabled: true
        command: ["/usr/bin/python3",page.link.script,"campus"]
        property string operation: ""
        onStarted: {
            write(JSON.stringify({op:operation,ip:host.value.trim(),port:port.value.trim(),code:operation==="pair"?pin.value:""})+"\n")
            pin.clear()
            if (operation==="pair") port.clear()
        }
    }
    function wifiDo(op) {
        if (wifiJob.running) return
        wifiJob.operation=op
        wifiJob.running=true
    }

    property string hint: ""
    function explain(task) {
        return ({clipboardPull:"On Android 15, tap Send clipboard in Quick Settings before pulling.",
                 clipboardPush:"Send the current desktop text to the phone clipboard.",
                 browse:"Open phone storage in Files, mounting it if needed.",
                 mount:"Connect the folders shared in KDE Connect.",
                 unmount:"Disconnect storage when file transfers have finished.",
                 muteCall:"Silence an incoming ringtone. This does not mute your microphone.",
                 share:"Select one or more local files to send to this phone."})[task] || ""
    }
    implicitWidth: Math.min(960, Math.max(760, screenState.modelData.width - 106))
    implicitHeight: 478
    function press(key) {
        if (key === "notifications") {
            screenState.dashboard = false
            screenState.sidebar = true
        } else if (key === "widgets") {
            screenState.dashboard = false
            Quickshell.execDetached(["qs","ipc","-c","desktop-widget-control","call","desktopWidgets","edit"])
        } else {
            link.run(key)
            if (["preferences","compose","share","sms","keyboard","browse"].includes(key))
                screenState.dashboard = false
        }
    }
    component Card: Rectangle {
        radius: Tokens.rounding.extraLarge
        property color tint: page.accent
        color: Qt.tint(Colours.tPalette.m3surfaceContainer,Qt.alpha(tint,.065))
        border.width: 1
        border.color: Qt.alpha(tint,.13)
        Layout.fillWidth: true
        Layout.fillHeight: true
    }
    component Title: StyledText {
        font.pixelSize: 18
        font.weight: Font.DemiBold
        elide: Text.ElideRight
        Layout.fillWidth: true
    }
    component Small: StyledText {
        font.pixelSize: 13
        color: page.muted
        Layout.fillWidth: true
        elide: Text.ElideRight
    }
    component Act: PhoneButton {
        required property string task
        enabled: page.link.can(task)
        onTapped: page.press(task)
    }
    RowLayout {
        anchors.fill: parent
        spacing: 12
        ColumnLayout {
            Layout.preferredWidth: 315
            Layout.fillHeight: true
            Layout.fillWidth: true
            spacing: 12
            Card {
                Layout.preferredHeight: 193
                color: Colours.palette.m3primaryContainer
                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 18
                    spacing: 5
                    RowLayout {
                        MaterialIcon { text: "smartphone"; color: Colours.palette.m3onPrimaryContainer }
                        Title { text: page.device.name; color: Colours.palette.m3onPrimaryContainer }
                        Act { task: "device"; glyph: "swap_horiz"; visible: enabled; implicitHeight:32 }
                        Act { task: "refresh"; glyph: "refresh"; implicitHeight:32 }
                    }
                    Small { text: page.link.status; color: Colours.palette.m3onPrimaryContainer }
                    RowLayout {
                        StyledText {
                            text: page.link.charge
                            font.pixelSize: 38
                            font.weight: Font.DemiBold
                            color: Colours.palette.m3onPrimaryContainer
                        }
                        Small {
                            horizontalAlignment: Text.AlignRight
                            color: Colours.palette.m3onPrimaryContainer
                            text: page.minutes > 0 ? ("≈ " + Math.floor(page.minutes / 60) + " h " +
                                  page.minutes % 60 + " m " + (page.device.charging ? "to full" : "left")) : ""
                        }
                    }
                    Rectangle {
                        Layout.fillWidth: true
                        implicitHeight: 8
                        radius: 4
                        color: Qt.alpha(Colours.palette.m3onPrimaryContainer,0.17)
                        Rectangle {
                            width: parent.width * Math.max(0, Math.min(100, page.device.level)) / 100
                            height: parent.height
                            radius: 4
                            color: Colours.palette.m3onPrimaryContainer
                        }
                    }
                    RowLayout {
                        Layout.topMargin: 6
                        Act { task: "ring"; glyph: "ring_volume"; label: "Find phone"; Layout.fillWidth: true }
                        Act { task: "ping"; glyph: "sensors"; label: "Ping"; Layout.fillWidth: true }
                    }
                }
            }
            Card {
                Layout.preferredHeight: 179
                tint: Colours.palette.m3tertiary
                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 16
                    spacing: 5
                    RowLayout {
                        MaterialIcon { text: "graphic_eq"; color: page.accent }
                        Title { text: page.media.title || "Phone audio" }
                        Act { task: "player"; visible: enabled; glyph: "swap_horiz"; implicitHeight: 30 }
                    }
                    Small { text: page.media.artist || (page.media.bus ? "GSConnect media" : "Start playback on your phone") }
                    RowLayout {
                        Act { task: "Previous"; glyph: "skip_previous"; Layout.fillWidth:true }
                        Act { task: "PlayPause"; glyph: page.media.playing ? "pause" : "play_arrow"; prominent:true; Layout.fillWidth:true }
                        Act { task: "Next"; glyph: "skip_next"; Layout.fillWidth:true }
                    }
                    RowLayout {
                        Act { task:"quieter"; glyph:"volume_down"; implicitHeight:34 }
                        Rectangle {
                            Layout.fillWidth:true
                            implicitHeight:6
                            radius:3
                            color: Colours.palette.m3surfaceContainerHighest
                            Rectangle { width: parent.width*page.media.volume/100; height: parent.height; radius:3; color:page.accent }
                        }
                        StyledText { text: page.media.bus ? page.media.volume+"%" : "—"; font.pixelSize: 13 }
                        Act { task:"louder"; glyph:"volume_up"; implicitHeight:34 }
                    }
                }
            }
        }
        ColumnLayout {
            Layout.preferredWidth: 525
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 12
            Card {
                Layout.preferredHeight: 148
                tint: Colours.palette.m3secondary
                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 14
                    spacing: 6
                    RowLayout {
                        MaterialIcon { text:"screen_share"; color:page.accent }
                        Title { text: page.link.optionsOpen ? "Mirror options" : "Screen mirror" }
                        PhoneButton { label:page.networkOpen?"Actions":"Wi-Fi setup"; implicitHeight:34; onTapped:page.networkOpen=!page.networkOpen }
                        Act { task:"options"; glyph:page.link.optionsOpen ? "arrow_back":"tune"
                              label:page.link.optionsOpen ? "Back":"Options"; implicitHeight:34 }
                    }
                    Small {
                        text:page.link.feedback || (page.link.optionsOpen ? "Applies to the next mirror session." :
                             "Mirror detects paired Wi-Fi, USB or your hotspot. Hotspot setup is for private use only.")
                        wrapMode:Text.WordWrap
                        maximumLineCount:2
                        color:page.link.confirmSetup ? page.accent : page.muted
                    }
                    RowLayout {
                        visible: !page.link.optionsOpen
                        Act { task:"setup"; glyph:"usb"; label:page.link.confirmSetup ? "Enable TCP":"Hotspot"; Layout.fillWidth:true }
                        Act { task:"mirror"; glyph:"wifi"; label:"Mirror"; prominent:true; Layout.fillWidth:true }
                        Act { task:"usb"; glyph:"cable"; label:"USB only"; Layout.fillWidth:true }
                        Act { task:"tcpOff"; glyph:"link_off"; label:"TCP off"; Layout.fillWidth:true }
                    }
                    RowLayout {
                        visible:page.link.optionsOpen
                        Act { task:"quality"; glyph:"aspect_ratio"; label:page.link.quality; Layout.fillWidth:true }
                        Act { task:"audio"; glyph:"volume_up"; label:page.link.mirrorState.audio ? "Audio on":"Audio off"; Layout.fillWidth:true }
                        Act { task:"dark"; glyph:"smartphone"; label:page.link.mirrorState.dark ? "Screen off":"Screen on"; Layout.fillWidth:true }
                    }
                }
            }
            Card {
                Layout.preferredHeight: 330

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 16
                    spacing: 7
                    visible: page.networkOpen
                    RowLayout {
                        Title { text: "Shared Wi-Fi" }
                        PhoneButton { glyph:"arrow_back"; label:"Back"; implicitHeight:32; onTapped:page.networkOpen=false }
                    }
                    Small { text:"1   On your phone, enable Wireless debugging → Pair with pairing code."; wrapMode:Text.WordWrap; maximumLineCount:2 }
                    Small { text:"Enter the phone IP, pairing port and code. Skip Pair if already paired."; wrapMode:Text.WordWrap; maximumLineCount:2 }
                    RowLayout {
                        Entry { id:host; hint:"Phone IPv4"; Layout.preferredWidth: 160 }
                        Entry { id:port; hint:"Port"; Layout.preferredWidth: 80 }
                        Entry { id:pin; hint:"6-digit code"; secret:true; Layout.preferredWidth: 110 }
                    }
                    Small { text:"2   Replace the port with the one on the main Wireless debugging screen."; wrapMode:Text.WordWrap; maximumLineCount:2 }
                    RowLayout {
                        enabled: !wifiJob.running && !page.link.mirrorState.busy
                        PhoneButton { label:"Pair"; glyph:"key"; enabled:pin.value.length===6 && !!port.value; Layout.fillWidth:true; onTapped:page.wifiDo("pair") }
                        PhoneButton { label:"Connect"; glyph:"screen_share"; prominent:true; enabled:!!port.value && !pin.value; Layout.fillWidth:true; onTapped:page.wifiDo("connect") }
                        PhoneButton { label:"GSConnect"; glyph:"sync"; Layout.fillWidth:true; onTapped:page.wifiDo("gs") }
                    }
                    Small { text:"GSConnect uses only the IP. If peer traffic is blocked, try USB mirroring."; wrapMode:Text.WordWrap; maximumLineCount:2 }
                }

                ColumnLayout {
                    visible: !page.networkOpen
                    anchors.fill: parent
                    anchors.margins: 16
                    spacing: 8
                    RowLayout {
                        MaterialIcon { text:"devices"; color:page.accent }
                        Title { text:"Quick actions" }
                        Act { task:"preferences"; glyph:"settings"; label:"GSConnect"; implicitHeight:34 }
                    }
                    GridLayout {
                        columns:3
                        columnSpacing:7
                        rowSpacing:7
                        Layout.fillHeight:true
                        Layout.fillWidth:true
                        Repeater {
                            model: [
                                ["sms","sms","Messages"],["share","upload_file","Send files"],["compose","link","Text or link"],
                                ["clipboardPush","content_copy","Push clip"],["clipboardPull","content_paste","Pull clip"],["keyboard","keyboard","Remote input"],
                                ["browse","folder_open","Browse"],["storage","storage","Mount"],["muteCall","ring_volume","Silence ring"],
                                ["notifications","notifications","Alerts"],["widgets","widgets","Widgets"],["refresh","sync","Refresh"]
                            ]
                            delegate: Act {
                                required property var modelData
                                required property int index
                                readonly property bool storage: modelData[0]==="storage"
                                task: storage ? (page.device.mounted ? "unmount" : "mount") : modelData[0]
                                glyph: storage && page.device.mounted ? "eject" : modelData[1]
                                label: storage && page.device.mounted ? "Unmount" : modelData[2]
                                tone: index<3 ? 3 : index<6 ? 1 : index<9 ? 2 : 0
                                onHoveredChanged: page.hint = hovered ? page.explain(task) : ""
                                Layout.fillWidth:true
                                Layout.fillHeight:true
                                Layout.preferredWidth:1
                            }
                        }
                    }
                    RowLayout {
                        Layout.fillWidth:true
                        Layout.preferredHeight:36
                        spacing:8
                        MaterialIcon {
                            text: page.link.activity.error ? "error" : page.device.mounted ? "folder_open" : "info"
                            color: page.link.activity.error ? Colours.palette.m3error : page.accent
                        }
                        Small {
                            text: page.link.actionMessage || page.hint || (!page.device.online ? "Open GSConnect to pair or reconnect." :
                                page.device.mounted ? "Storage mounted  ·  Browse opens Files" :
                                "Browse mounts automatically  ·  Pull uses the last clip sent by your phone")
                            maximumLineCount:2
                            wrapMode:Text.WordWrap
                            color: page.link.activity.error ? Colours.palette.m3error : page.muted
                        }
                    }
                }
            }
        }
    }
}
