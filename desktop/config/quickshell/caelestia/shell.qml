//@ pragma Env QS_CRASHREPORT_URL=https://github.com/caelestia-dots/shell/issues/new?template=crash.yml
//@ pragma DefaultEnv QS_NO_RELOAD_POPUP=1
//@ pragma DefaultEnv QS_DROP_EXPENSIVE_FONTS=1
//@ pragma DefaultEnv QSG_RENDER_LOOP=threaded
//@ pragma DefaultEnv QT_QUICK_FLICKABLE_WHEEL_DECELERATION=10000

import "modules"
import "modules/drawers"
import "modules/background"
import "modules/areapicker"
import "modules/lock"
import QtQuick
import Quickshell
import qs.services

ShellRoot {
    id: root

    settings.watchFiles: false
    readonly property var screenTimeTracker: OrbitScreenTime

    Binding {
        target: ShellState
        property: "shellRoot"
        value: root
    }

    Binding {
        target: ShellState
        property: "orbitSecure"
        value: lock.lock.secure
    }
    Connections {
        target: ShellState
        function onOrbitSecureChanged(): void {
            Quickshell.execDetached(["/usr/bin/qs", "ipc", "-c", "desktop-widget-control",
                "call", "orbitPower", "screen", ShellState.orbitSecure ? "locked" : "awake"])
        }
    }
    GSFLoader {}
    ServiceLoader {}

    Background {}
    Drawers {}
    OrbitZoom {}
    AreaPicker {}
    Lock {
        id: lock
    }

    Shortcuts {}
    BatteryMonitor {}
    IdleMonitors {
        lock: lock
    }
}
