pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Effects
import Quickshell
import Quickshell.Hyprland
import Quickshell.Services.Pipewire
import Caelestia.Components
import Caelestia.Config
import Caelestia.Services
import qs.components
import qs.services

Item {
    id: root

    required property ShellScreen screen
    required property Item wallpaper

    // Release the analyser when playback ends or a maximized client covers the output.
    readonly property var monitor: Hypr.monitorFor(screen)
    readonly property bool covered: {
        const m=root.monitor
        if (!m) return false
        const special=m.lastIpcObject?.specialWorkspace
        return Hyprland.toplevels.values.some(t=>{
            const c=t?.lastIpcObject
            if (!c || c.hidden || c.mapped===false || !c.at || !c.size) return false
            if (!c.pinned && c.workspace?.id!==m.activeWorkspace?.id && !(special?.name && special.id===c.workspace?.id)) return false
            return c.at[0]<=m.x && c.at[1]<=m.y && c.at[0]+c.size[0]>=m.x+root.screen.width &&
                c.at[1]+c.size[1]>=m.y+root.screen.height
        })
    }
    readonly property var playbackLinks: !covered && !ShellState.orbitSecure && !orbitFullscreen && Config.background.visualiser.enabled
            ? Pipewire.links.values.filter(link => link?.target?.isSink && !link.target.isStream) : []
    PwObjectTracker { objects: root.playbackLinks }
    readonly property bool needBars: !Pipewire.ready
            || !Audio.sink || (Players.active?.isPlaying ?? false)
            || root.playbackLinks.some(link => link && link.state !== PwLinkState.Paused
                && link.state !== PwLinkState.Unlinked && link.state !== PwLinkState.Error)
    Timer {
        id: tail
        interval: 550
    }
    onNeedBarsChanged: {
        if (needBars) tail.stop()
        else tail.restart()
    }
    readonly property bool orbitFullscreen: Hypr.monitorFor(screen)?.activeWorkspace?.toplevels?.values.some(t => {
        const c=t?.lastIpcObject
        return !!c && !c.hidden && c.fullscreen === 2 && !c.floating
    }) ?? false
    readonly property bool shouldBeActive: root.visible && !covered && !ShellState.orbitSecure && !orbitFullscreen && (needBars || tail.running) && Config.background.visualiser.enabled && (!Config.background.visualiser.autoHide || (Hypr.monitorFor(screen)?.activeWorkspace?.toplevels?.values.every(t => t.lastIpcObject?.floating) ?? true))
    property real offset: shouldBeActive ? 0 : screen.height * 0.2

    opacity: shouldBeActive ? 1 : 0

    Loader {
        asynchronous: true
        anchors.fill: parent
        active: root.opacity > 0 && Config.background.visualiser.blur

        sourceComponent: MultiEffect {
            source: root.wallpaper
            maskSource: wrapper
            maskEnabled: true
            blurEnabled: true
            blur: 1
            blurMax: 32
            autoPaddingEnabled: false
        }
    }

    Item {
        id: wrapper

        anchors.fill: parent
        layer.enabled: root.opacity > 0 && Config.background.visualiser.blur

        Loader {
            asynchronous: true
            anchors.fill: parent
            anchors.topMargin: root.offset
            anchors.bottomMargin: -root.offset

            active: root.opacity > 0

            sourceComponent: Item {
                ServiceRef {
                    service: Audio.cava
                }

                VisualiserBars {
                    id: bars

                    anchors.fill: parent
                    anchors.margins: Config.border.thickness
                    anchors.leftMargin: (ShellState.componentsFor(root.screen)?.bar?.exclusiveZone ?? 0) + Tokens.spacing.small * Config.background.visualiser.spacing

                    values: Audio.cava.values
                    primaryColor: Qt.alpha(Colours.palette.m3primary, 0.7)
                    secondaryColor: Qt.alpha(Colours.palette.m3inversePrimary, 0.7)
                    rounding: Tokens.rounding.medium * Config.background.visualiser.rounding
                    spacing: Tokens.spacing.extraSmall * Config.background.visualiser.spacing
                    animationDuration: Tokens.anim.durations.normal

                    Behavior on anchors.leftMargin {
                        Anim {}
                    }
                }

                FrameAnimation {
                    running: root.opacity > 0 && !bars.settled
                    onTriggered: bars.advance(frameTime)
                }
            }
        }
    }

    Behavior on offset {
        Anim {}
    }

    Behavior on opacity {
        Anim {
            type: Anim.DefaultEffects
        }
    }
}
