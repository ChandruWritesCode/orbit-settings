import QtQuick
import Quickshell
import Quickshell.Io

Item {
    id: link
    readonly property bool focusBusy: focusAction.running
    function toggleFocus(candidate) {
        if (focusBusy || (!dataSet.focusBus && !candidate)) return
        const args = dataSet.focusBus ? ["off"] : ["on", candidate.path, candidate.bus]
        focusAction.command = ["/usr/bin/python3", Quickshell.shellPath("modules/dashboard/orbit_focus.py"), ...args]
        focusAction.running = true
    }
    Process { id: focusAction }
    property bool active: false
    readonly property string script: Quickshell.shellPath("modules/dashboard/orbit_phone.py")
    property var dataSet: ({ phones: [], status: "Looking for your phone…" })
    property string selectedPath: ""
    property string selectedPlayer: ""
    readonly property var phones: dataSet.phones
    readonly property var mirrorState: dataSet.mirror || ({quality:0,audio:true,dark:false})
    property bool confirmSetup: false
    property bool optionsOpen: false
    readonly property string feedback: confirmSetup ? "Trusted hotspot only · Enable ADB on TCP 5555?" :
        (mirrorState.message || "")
    readonly property string quality: ["Native","1280p","960p"][mirrorState.quality || 0]
    Component.onCompleted: if (active && !watcher.running) watcher.running=true
    Timer { id: cancelSetup; interval:12000; onTriggered:link.confirmSetup=false }
    onActiveChanged: {
        if (!active) { confirmSetup=false; optionsOpen=false; retry.stop() }
        watcher.running=active
    }
    readonly property var phone: phones.find(p => p.path === selectedPath) || phones[0] ||
        ({name: "GSConnect", online:false, path:"", actions:[], players:[], level:-1, strength:-1, seconds:0})
    readonly property var activity: phone.activity || ({})
    readonly property string actionMessage: activity.message || ""
    readonly property bool storageBusy: ["browse","mount","unmount"].includes(activity.busy)
    readonly property var player: phone.players.find(p => p.bus === selectedPlayer) || phone.players[0] ||
        ({bus:"", title:"", artist:"", controls:[], volume:0, playing:false})
    readonly property string charge: phone.level >= 0 ? phone.level + "%" : "—"
    readonly property string status: !phone.path ? (dataSet.error || dataSet.status) : !phone.online ? "Disconnected" :
        [phone.charging ? "Charging" : "Connected", phone.network,
         phone.strength >= 0 ? Math.min(4,phone.strength) + "/4" : ""].filter(Boolean).join("  ·  ")
    function can(key) {
        if (["setup","mirror","usb","tcpOff","audio","dark","quality"].includes(key)) return !mirrorState.busy
        if (["preferences","refresh","options","notifications","widgets","details"].includes(key)) return true
        if (key === "device") return phones.length > 1
        if (key === "player") return phone.players.length > 1
        if (key === "share") return phone.actions.includes("shareFile")
        if (key === "browse") return !storageBusy && (phone.mounted || phone.actions.includes("mount"))
        if (key === "mount" || key === "unmount") return !storageBusy && phone.actions.includes(key)
        if (key.startsWith("clipboard") && (activity.busy || "").startsWith("clipboard")) return false
        if (key === "compose") return phone.actions.includes("shareText") || phone.actions.includes("shareUri")
        return phone.actions.includes(key) || player.controls.includes(key)
    }
    function run(key) {
        if (!can(key)) return
        if (key === "setup" && !confirmSetup) {
            confirmSetup = true
            cancelSetup.restart()
            return
        }
        confirmSetup = false
        if (key === "options") { optionsOpen = !optionsOpen; return }
        if (key === "refresh") {
            // Keep the visibility binding intact across refresh and reconnect.
            watcher.running = false
            retry.restart()
        }
        if (key === "device") {
            selectedPath = phones[(phones.indexOf(phone)+1)%phones.length].path
            selectedPlayer = ""
        } else if (key === "player") {
            selectedPlayer = phone.players[(phone.players.indexOf(player)+1)%phone.players.length].bus
        } else {
            Quickshell.execDetached(["/usr/bin/python3", script, "do", key, phone.path, player.bus])
        }
    }
    Timer {
        id: retry
        interval: 1500
        onTriggered: if (link.active && !watcher.running) watcher.running = true
    }
    Process {
        id: watcher
        command: ["/usr/bin/python3", link.script, "watch"]
        onExited: if (link.active) retry.restart()
        stdout: SplitParser {
            onRead: line => {
                if (!line.trim()) return
                try { link.dataSet = JSON.parse(line) } catch (e) { console.warn("Orbit Phone: invalid device update") }
            }
        }
    }
}
