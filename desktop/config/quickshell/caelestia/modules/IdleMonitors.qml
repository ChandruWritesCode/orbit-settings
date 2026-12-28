pragma ComponentBehavior: Bound

import "lock"
import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Wayland as Wayland
import Quickshell.Services.UPower
import Caelestia.Config
import Caelestia.Services
import qs.services

Scope {
    id: root

    required property Lock lock
    readonly property bool hasPlayer: Players.list.some(p => p.isPlaying)
    readonly property bool isCharging: !UPower.onBattery
    readonly property bool fullscreenAwake: Hypr.monitors.values.some(m =>
        m?.activeWorkspace?.toplevels.values.some(t => {
            const w = t.lastIpcObject
            return w?.fullscreen > 1 && !w.hidden && w.mapped !== false
        }) ?? false)

    Wayland.IdleInhibitor {
        enabled: root.fullscreenAwake && !root.lock.lock.locked
        window: PanelWindow {
            implicitWidth: 0
            implicitHeight: 0
            color: "transparent"
            mask: Region {}
        }
    }

    readonly property bool enabled: {
        if (fullscreenAwake && !root.lock.lock.locked)
            return false;
        if (GlobalConfig.general.idle.inhibitWhenAudio && hasPlayer)
            return false;
        if (GlobalConfig.general.idle.inhibitWhenCharging && isCharging)
            return false;
        return true;
    }

    function handleIdleAction(action: var): void {
        if (!action)
            return;

        if (action === "dpms off" || action === "dpms on") OrbitLive.off = action === "dpms off"
        if (action === "lock")
            lock.lock.locked = true;
        else if (action === "unlock")
            lock.lock.locked = false;
        else if (typeof action === "string")
            Hypr.dispatch(Hypr.usingLua && ["dpms off", "dpms on"].includes(action) ? `hl.dsp.dpms({ action = "${action === "dpms off" ? "disable" : "enable"}" })` : action);
        else if (!SessionManager.exec(action))
            Quickshell.execDetached(action);
    }

    Connections {
        function onResumed(): void { OrbitLive.asleep=false; OrbitLive.off=false }
        function onAboutToSleep(): void {
            OrbitLive.asleep=true
            if (GlobalConfig.general.idle.lockBeforeSleep)
                root.lock.lock.locked = true;
        }

        function onLockRequested(): void {
            root.lock.lock.locked = true;
        }

        function onUnlockRequested(): void {
            root.lock.lock.unlock();
        }

        target: SessionManager
    }


    // Orbit OLED: dim the built-in panel only, never raise an already dim level.
    property real orbitSaved: -1
    property real orbitDim: -1
    function orbitBrightness(idle: bool): void {
        const panel = Brightness.getMonitor("eDP-1")
        if (!panel || panel.isDdc) return
        if (idle) {
            if (orbitSaved >= 0 || !(panel.brightness > 0.15)) return
            orbitSaved = panel.brightness
            orbitDim = Math.max(0.12, Math.round(orbitSaved * 40) / 100)
            panel.setBrightness(orbitDim)
        } else if (orbitSaved >= 0) {
            if (Math.abs(panel.brightness - orbitDim) < 0.005)
                panel.setBrightness(orbitSaved)
            orbitSaved = -1
        }
    }
    IdleMonitor {
        id: orbitDimmer
        enabled: root.enabled && UPower.onBattery
        timeout: 60
        respectInhibitors: true
        onIsIdleChanged: root.orbitBrightness(enabled && isIdle)
        onEnabledChanged: if (!enabled) root.orbitBrightness(false)
    }

    Variants {
        model: GlobalConfig.general.idle.timeouts.values

        IdleMonitor {
            required property var modelData

            enabled: {
                if (!root.enabled || !(modelData.enabled ?? true))
                    return false;
                if (modelData.inhibitWhenAudio && root.hasPlayer)
                    return false;
                if (modelData.inhibitWhenCharging && root.isCharging)
                    return false;
                return true;
            }
            // Keep earlier custom timeouts, never delay the lock.
            timeout: UPower.onBattery && (modelData.idleAction === "dpms off" || modelData.idleAction === "lock")
                     ? Math.min(180,modelData.timeout) : modelData.timeout
            respectInhibitors: modelData.respectInhibitors ?? true
            onIsIdleChanged: root.handleIdleAction(isIdle ? modelData.idleAction : modelData.returnAction)
        }
    }
}
