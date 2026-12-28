pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Widgets
import Caelestia
import Caelestia.Config
import Caelestia.I18n
import qs.components
import qs.components.filedialog
import qs.services

Item {
    id: root

    required property ScreenState screenState
    required property FileDialog facePicker

    PhoneLink {
        id: handset
        active: root.screenState.dashboard && !ShellState.orbitSecure &&
            (root.dashboardTabs[view.currentIndex]?.component === phoneComponent ||
             root.dashboardTabs[view.currentIndex]?.component === mediaComponent ||
             ((OrbitDashboard.cards.mini || (OrbitDashboard.cards.phoneTab && OrbitDashboard.cards.phoneStrip)) &&
              root.dashboardTabs[view.currentIndex]?.component === dashComponent))
    }

    readonly property var dashboardTabs: {
        const allTabs = [
            {
                component: dashComponent,
                iconName: "dashboard",
                text: Tr.tr("Dashboard"),
                enabled: Config.dashboard.showDashboard
            },
            {
                component: mediaComponent,
                iconName: "queue_music",
                text: Tr.tr("Media"),
                enabled: Config.dashboard.showMedia
            },
            {
                component: phoneComponent,
                iconName: "smartphone",
                text: "Phone",
                enabled: OrbitDashboard.cards.phoneTab
            },
            {
                component: performanceComponent,
                iconName: "speed",
                text: Tr.tr("Performance"),
                enabled: Config.dashboard.showPerformance
            },
            {
                component: weatherComponent,
                iconName: "cloud",
                text: Tr.tr("Weather"),
                enabled: Config.dashboard.showWeather
            }
        ];
        allTabs.push({component:timeComponent,iconName:"timelapse",text:"Screen time",enabled:true})
        return allTabs.filter(tab => tab.enabled);
    }

    readonly property real nonAnimWidth: view.implicitWidth + viewWrapper.anchors.margins * 2
    readonly property real nonAnimHeight: tabs.implicitHeight + tabs.anchors.topMargin + view.implicitHeight + viewWrapper.anchors.margins * 2

    implicitWidth: nonAnimWidth
    implicitHeight: nonAnimHeight

    Tabs {
        id: tabs

        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.topMargin: CUtils.clamp(anchors.margins - Config.border.thickness, 0, anchors.margins)
        anchors.margins: Tokens.padding.large

        nonAnimWidth: root.nonAnimWidth - anchors.margins * 2
        screenState: root.screenState
        tabs: root.dashboardTabs
    }

    ClippingRectangle {
        id: viewWrapper

        anchors.top: tabs.bottom
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: Tokens.padding.large

        radius: Tokens.rounding.large
        color: "transparent"

        Flickable {
            id: view

            readonly property int currentIndex: root.screenState.dashboardTab
            readonly property Item currentItem: {
                repeater.count; // Trigger update on count change
                return repeater.itemAt(currentIndex);
            }

            anchors.fill: parent

            flickableDirection: Flickable.HorizontalFlick

            implicitWidth: currentItem?.implicitWidth ?? 0
            implicitHeight: currentItem?.implicitHeight ?? 0

            contentX: currentItem?.x ?? 0
            contentWidth: row.implicitWidth
            contentHeight: row.implicitHeight

            onContentXChanged: {
                if (!moving || !currentItem)
                    return;

                const x = contentX - currentItem.x;
                if (x > currentItem.implicitWidth / 2)
                    root.screenState.dashboardTab = Math.min(root.screenState.dashboardTab + 1, tabs.count - 1);
                else if (x < -currentItem.implicitWidth / 2)
                    root.screenState.dashboardTab = Math.max(root.screenState.dashboardTab - 1, 0);
            }

            onDragEnded: {
                if (!currentItem)
                    return;

                const x = contentX - currentItem.x;
                if (x > currentItem.implicitWidth / 10)
                    root.screenState.dashboardTab = Math.min(root.screenState.dashboardTab + 1, tabs.count - 1);
                else if (x < -currentItem.implicitWidth / 10)
                    root.screenState.dashboardTab = Math.max(root.screenState.dashboardTab - 1, 0);
                else
                    contentX = Qt.binding(() => currentItem?.x ?? 0);
            }

            RowLayout {
                id: row

                Repeater {
                    id: repeater

                    model: ScriptModel {
                        values: root.dashboardTabs
                    }

                    delegate: Loader {
                        id: paneLoader

                        required property int index
                        required property var modelData

                        Layout.alignment: Qt.AlignTop

                        sourceComponent: modelData.component

                        Component.onCompleted: active = Qt.binding(() => {
                            if (index === view.currentIndex)
                                return true;
                            const vx = Math.floor(view.visibleArea.xPosition * view.contentWidth);
                            const vex = Math.floor(vx + view.visibleArea.widthRatio * view.contentWidth);
                            return (vx >= x && vx <= x + implicitWidth) || (vex >= x && vex <= x + implicitWidth);
                        })
                    }
                }
            }

            Component {
                id: phoneComponent
                PhonePage { link: handset; screenState: root.screenState }
            }

            Component { id: timeComponent; Item { implicitWidth: 1040; implicitHeight: 388; ScreenTimePage { anchors.fill: parent; showing: root.screenState.dashboard && !ShellState.orbitSecure && root.dashboardTabs[view.currentIndex]?.component === timeComponent } } }

            Component {
                id: dashComponent

                Item {
                    implicitWidth: Math.max(540, cards.implicitWidth)
                    implicitHeight: cards.implicitHeight + 74 + (phoneRow.visible ? 74 : 0)
                    Rectangle {
                        id: screenChip
                        anchors.bottom: parent.bottom
                        width: parent.width
                        height: 64
                        radius: Tokens.rounding.extraLarge
                        readonly property color accent: Colours.palette.m3primary
                        readonly property var stats: OrbitScreenTime.report(0)
                        readonly property var topApp: stats.list.find(item=>item.app.length>0)
                        readonly property var entry: topApp ? DesktopEntries.heuristicLookup(topApp.app) : null
                        color: Qt.tint(Colours.tPalette.m3surfaceContainer,Qt.alpha(accent,hover.hovered ? .18 : .095))
                        border.color: Qt.alpha(accent,.16)
                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 18
                            anchors.rightMargin: 14
                            spacing: 14
                            MaterialIcon { text:"timelapse"; color:screenChip.accent; fontStyle:Tokens.font.icon.medium }
                            Column {
                                StyledText { text:"Screen time today"; font.pixelSize:13; color:Colours.palette.m3onSurfaceVariant }
                                StyledText { text:OrbitScreenTime.today; font.weight:Font.DemiBold; font.pixelSize:19 }
                            }
                            Column {
                                visible: screenChip.width>=680
                                StyledText { text:"Yesterday"; font.pixelSize:13; color:Colours.palette.m3onSurfaceVariant }
                                StyledText {
                                    readonly property real elapsed: OrbitScreenTime.report(1).total
                                    text:elapsed ? OrbitScreenTime.duration(elapsed) : "—"
                                    font.weight: Font.DemiBold
                                    font.pixelSize:17
                                }
                            }
                            Item {
                                Layout.fillWidth:true
                                Layout.preferredHeight:38
                                Layout.leftMargin:6
                                Layout.rightMargin:6
                                Row {
                                    id: miniPlot
                                    anchors.fill:parent
                                    spacing:3
                                    Repeater {
                                        model:24
                                        delegate: Rectangle {
                                            required property int index
                                            readonly property real amount:screenChip.stats.bars[index].v
                                            anchors.bottom:parent.bottom
                                            width:Math.max(1,(miniPlot.width-69)/24)
                                            height:amount ? Math.max(6,miniPlot.height*amount/Math.max(1,screenChip.stats.peak)) : 3
                                            radius:width/2
                                            color:amount ? screenChip.accent : Qt.alpha(screenChip.accent,.24)
                                        }
                                    }
                                }
                            }
                            ColumnLayout {
                                visible: screenChip.width>=620
                                Layout.preferredWidth:Math.min(212,screenChip.width*.25)
                                Layout.maximumWidth:Math.min(212,screenChip.width*.25)
                                spacing:2
                                StyledText { text:"Most used"; font.pixelSize:13; color:Colours.palette.m3onSurfaceVariant }
                                RowLayout {
                                    Layout.fillWidth:true
                                    StyledText {
                                        Layout.fillWidth:true
                                        Layout.minimumWidth:0
                                        text:screenChip.entry?.name || screenChip.topApp?.app || "—"
                                        font.weight:Font.DemiBold
                                        font.pixelSize:15
                                        elide:Text.ElideRight
                                    }
                                    StyledText {
                                        text:screenChip.topApp ? OrbitScreenTime.duration(screenChip.topApp.ms) : ""
                                        color:screenChip.accent
                                        font.pixelSize:14
                                    }
                                }
                            }
                            MaterialIcon { text:"chevron_right"; color:screenChip.accent }
                        }
                        HoverHandler { id:hover; cursorShape:Qt.PointingHandCursor }
                        TapHandler { onTapped: root.screenState.dashboardTab=root.dashboardTabs.findIndex(t=>t.component===timeComponent) }
                    }
                    PhoneStrip {
                        id: phoneRow
                        width: parent.width
                        anchors.bottom: parent.bottom
                        anchors.bottomMargin: 74
                        visible: OrbitDashboard.cards.phoneStrip && OrbitDashboard.cards.phoneTab
                        link: handset
                        onDismiss: root.screenState.dashboard=false
                        onOpenPhone: root.screenState.dashboardTab = root.dashboardTabs.findIndex(tab => tab.component === phoneComponent)
                    }
                    Dash {
                        focusLink: handset
                        id: cards
                        anchors.horizontalCenter: parent.horizontalCenter
                        screenState: root.screenState
                        facePicker: root.facePicker
                    }
                }
            }

            Component {
                id: mediaComponent

                Media {
                    focusLink: handset
                    screenState: root.screenState
                }
            }

            Component {
                id: performanceComponent

                Item {
                    implicitWidth: Math.max(540, stats.implicitWidth)
                    implicitHeight: stats.implicitHeight
                    Performance {
                        id: stats
                        anchors.centerIn: parent
                    }
                }
            }

            Component {
                id: weatherComponent

                WeatherTab {}
            }

            Behavior on contentX {
                Anim {}
            }
        }
    }

    Behavior on implicitWidth {
        Anim {}
    }

    Behavior on implicitHeight {
        Anim {}
    }
}
