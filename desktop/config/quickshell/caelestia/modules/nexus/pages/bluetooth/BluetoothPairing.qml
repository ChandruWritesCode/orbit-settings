pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import Quickshell.Bluetooth
import Caelestia.Config
import Caelestia.I18n
import qs.components
import qs.components.controls
import qs.services
import qs.utils
import qs.modules.nexus.common

PageBase {
    id: root

    readonly property BluetoothAdapter adapter: Bluetooth.defaultAdapter // qmllint disable unresolved-type

    property string pairingPath: ""
    property bool ownsScan: false
    function setScan(on: bool): void {
        if (on && adapter?.enabled && !pairJob.running && !ownsScan) {
            if (!adapter.discovering) {
                ownsScan = true;
                adapter.discovering = true;
                scanLimit.restart();
            }
        } else if (!on && ownsScan) {
            scanLimit.stop();
            ownsScan = false;
            if (adapter?.enabled) adapter.discovering = false;
        }
    }
    readonly property Timer orbitScanTimer: Timer {
        id: scanLimit
        interval: 60000
        onTriggered: {
            root.setScan(false);
        }
    }
    readonly property Process orbitPairProcess: Process {
        id: pairJob
        onExited: code => {
            root.pairingPath = "";
            if (code === 0 && root.visible) root.nState.closeSubPage();
            else if (root.visible) root.setScan(true);
        }
    }
    function startPair(path: string): void {
        if (pairJob.running || !path) return;
        setScan(false);
        pairingPath = path;
        pairJob.command = ["/usr/bin/python3", Quickshell.env("HOME") + "/.local/state/orbit-bluetooth/action.py", "--action", "pair", path];
        pairJob.running = true;
    }

    title: Tr.tr("Pair new device")
    isSubPage: true

    Component.onCompleted: setScan(visible)
    Component.onDestruction: setScan(false)
    onVisibleChanged: setScan(visible)

    ColumnLayout {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: parent.top
        width: root.cappedWidth
        spacing: Tokens.spacing.extraSmall / 2

        Connections {
            function onEnabledChanged(): void {
                if (root.adapter && !root.adapter.enabled)
                    root.nState.closeSubPage();
            }

            target: root.adapter
        }

        ConnectedRect {
            Layout.fillWidth: true
            implicitHeight: headerText.implicitHeight + Tokens.padding.medium * 2
            first: true

            StateLayer {
                disabled: pairJob.running
                onClicked: {
                    if (root.ownsScan) root.setScan(false);
                    else if (root.adapter?.discovering) root.adapter.discovering = false;
                    else root.setScan(true);
                }
            }
            StyledText {
                id: headerText

                anchors.left: parent.left
                anchors.verticalCenter: parent.verticalCenter
                anchors.leftMargin: Tokens.padding.large
                anchors.verticalCenterOffset: Math.round(fontInfo.pointSize * 0.2)

                text: pairJob.running ? "Waiting for a saved pairing…" : root.adapter?.discovering ? "Scanning · tap to stop" : "Tap to scan again"
                color: Colours.palette.m3onSurfaceVariant
                font: Tokens.font.body.small
            }
        }

        ItemList {
            id: deviceList

            Layout.fillWidth: true
            showList: true
            extraHeight: scanIndicator.implicitHeight
            last: true
            placeholderIcon: "bluetooth_searching"
            placeholderText: pairJob.running ? "Pairing…" : root.adapter?.discovering ? "Searching for devices…" : "Scan paused"
            list.anchors.top: scanIndicator.bottom

            model: ScriptModel {
                values: Bluetooth.devices.values.filter(d => !d.bonded).sort((a, b) => (b.pairing - a.pairing) || a.name.localeCompare(b.name)) // qmllint disable unresolved-type
            }

            delegate: Item {
                id: newDevice

                required property BluetoothDevice modelData
                required property int index
                property real textOpacity: busy ? 0.5 : 1
                readonly property bool busy: (modelData?.pairing ?? false) || (root.pairingPath !== "" && root.pairingPath === modelData?.dbusPath)

                anchors.left: deviceList.list.contentItem.left
                anchors.right: deviceList.list.contentItem.right
                implicitHeight: newLayout.implicitHeight + newLayout.anchors.margins * 2

                Behavior on textOpacity {
                    Anim {
                        type: Anim.DefaultEffects
                    }
                }

                StateLayer {
                    radius: Tokens.rounding.extraSmall
                    bottomLeftRadius: newDevice.index === deviceList?.list.count - 1 ? Tokens.rounding.extraLarge : radius
                    bottomRightRadius: newDevice.index === deviceList?.list.count - 1 ? Tokens.rounding.extraLarge : radius
                    disabled: pairJob.running || (newDevice.modelData?.pairing ?? false)

                    onClicked: {
                        if (newDevice.modelData) root.startPair(newDevice.modelData.dbusPath);
                    }
                }

                RowLayout {
                    id: newLayout

                    anchors.fill: parent
                    anchors.margins: Tokens.padding.medium
                    anchors.leftMargin: Tokens.padding.largeIncreased
                    anchors.rightMargin: Tokens.padding.largeIncreased
                    spacing: Tokens.spacing.medium

                    MaterialIcon {
                        text: Icons.getBluetoothIcon(newDevice.modelData?.icon ?? "")
                        color: Colours.palette.m3onSurfaceVariant
                        fontStyle: Tokens.font.icon.medium
                        opacity: newDevice.textOpacity
                    }

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 0
                        opacity: newDevice.textOpacity

                        StyledText {
                            Layout.fillWidth: true
                            text: newDevice.modelData?.name || Tr.tr("Unknown device")
                            font: Tokens.font.body.small
                            elide: Text.ElideRight
                        }

                        StyledText {
                            Layout.fillWidth: true
                            text: newDevice.busy ? Tr.tr("Pairing...") : (newDevice.modelData?.address ?? "")
                            color: Colours.palette.m3outline
                            font: Tokens.font.label.small
                            elide: Text.ElideRight
                            animate: true
                        }
                    }

                    Loader {
                        asynchronous: true
                        active: opacity > 0
                        opacity: newDevice.busy ? 1 : 0

                        sourceComponent: LoadingIndicator {
                            implicitSize: Math.round(Tokens.font.icon.medium.pointSize * 1.3)
                        }

                        Behavior on opacity {
                            Anim {
                                type: Anim.DefaultEffects
                            }
                        }
                    }
                }
            }

            StyledProgressBar {
                id: scanIndicator

                anchors.left: parent.left
                anchors.right: parent.right
                anchors.top: parent.top
                anchors.margins: 1
                implicitHeight: Tokens.rounding.extraSmall
                indeterminate: root.adapter?.discovering ?? false

                Behavior on implicitHeight {
                    Anim {
                        type: Anim.DefaultEffects
                    }
                }
            }
        }
    }
}
