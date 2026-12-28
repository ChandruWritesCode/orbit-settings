pragma Singleton
import QtQuick
import QtMultimedia
import Quickshell
import Quickshell.Io
import Quickshell.Services.UPower
import qs.services

Singleton {
    id: live
    property var options: ({})
    property bool off: false
    property bool asleep: false
    property bool preparing: false
    property bool tail: false
    property string still: ""
    property real resumeAt: -1
    property int generation: 0
    readonly property bool automatic: options.automatic ?? true
    readonly property real startAt: automatic && resumeAt>=0 ? resumeAt : (clip?.start ?? 0)
    signal freeze()
    readonly property bool locked: ShellState.orbitSecure
    readonly property bool battery: UPower.onBattery
    readonly property var clip: battery && options.alternate ? options.alternate : options.main
    readonly property bool configured: !!options.enabled && !!clip?.poster
    readonly property bool awake: configured && !off && !asleep && !(battery && options.saver)
    readonly property int fade: options.fade ?? 650
    readonly property int tailMs: Math.round((options.seconds ?? 4)*1000)
    readonly property string poster: configured ? (automatic && still ? still : clip.poster) : ""
    // Alternate two session-local images so a failed seek never overwrites the visible one.
    function capture(ms) {
        if (extract.running || !awake || locked || !automatic) return
        const dir=Quickshell.env("XDG_RUNTIME_DIR")
        if (!dir || !clip.url.startsWith("file:///")) return
        extract.epoch=generation
        extract.at=Math.max(0,ms)
        extract.dest=dir+"/orbit-wall-"+(still.includes("orbit-wall-a.png") ? "b" : "a")+".png"
        const file=clip.optimized || (battery && options.alternate ? options.battery : options.video)
        extract.command=["/usr/bin/ffmpeg","-nostdin","-v","error","-y","-protocol_whitelist","file",
            "-threads","4","-filter_threads","1","-ss",String(Math.max(0,ms-1)/1000),"-i",file,
            "-map","0:V:0","-an","-sn","-dn","-frames:v","1","-vf","scale='min(iw,3840)':-2",
            "-threads","2","-compression_level","1","-abort_on","empty_output",
            "-update","1","-atomic_writing","1",extract.dest]
        extract.running=true
        limit.restart()
    }
    Timer {
        id: limit
        interval: 5000
        onTriggered: extract.running=false
    }
    Process {
        id: extract
        property int epoch: -1
        property real at: 0
        property string dest: ""
        onExited: code => {
            limit.stop()
            if (epoch!==live.generation || !live.awake || live.locked) return
            if (code===0) {
                live.resumeAt=at
                live.still="file://"+dest+"#"+Date.now()
            }
            live.generation++
        }
    }
    // One decoder per display. Only the video sink moves between surfaces.
    property var channels: ({})
    function attach(key, output, lockView) {
        const player = channels[key] || channel.createObject(live)
        channels[key] = player
        if (lockView) player.secureOutput = output
        else player.desktop = output
        return player
    }
    function detach(key, output) {
        const player = channels[key]
        if (!player) return
        if (player.desktop === output) player.desktop = null
        if (player.secureOutput === output) player.secureOutput = null
        if (!player.desktop && !player.secureOutput) {
            delete channels[key]
            player.destroy()
        }
    }
    Component {
        id: channel
        MediaPlayer {
            id: movie
            property var desktop: null
            property var secureOutput: null
            property bool loaded: false
            property real motion: 1
            property bool holding: false
            readonly property bool running: live.awake && (live.locked || live.preparing || live.tail)
            videoOutput: live.locked && !live.preparing ? (secureOutput || desktop) : (desktop || secureOutput)
            source: live.awake ? live.clip.url : ""
            loops: MediaPlayer.Infinite
            playbackRate: (live.options.speed ?? 1) * motion
            function syncPlayback() {
                if (!loaded || !live.awake) return
                if (running) {
                    coast.stop()
                    motion = 1
                    holding = false
                    if (!playing) play()
                } else if (!holding) {
                    pause()
                    if (seekable && live.automatic && live.resumeAt < 0)
                        position = live.startAt
                }
            }
            function freezePoint(ms) {
                const at = position >= duration ? 0 : position
                holding = true
                if (ms > 0) {
                    coast.duration = ms
                    coast.restart()
                } else pause()
                return at
            }
            function finishFreeze() {
                holding = false
                if (!running && loaded) {
                    pause()
                    if (seekable && live.resumeAt >= 0 && Math.abs(position-live.resumeAt)>45)
                        position = live.resumeAt
                }
            }
            property NumberAnimation coastAnimation: NumberAnimation {
                id: coast
                target: movie
                property: "motion"
                to: 0.15
                easing.type: Easing.OutCubic
            }
            onSourceChanged: {
                loaded = false
                holding = false
                coast.stop()
                motion = 1
            }
            onMediaStatusChanged: {
                if (mediaStatus === MediaPlayer.LoadedMedia && !loaded) {
                    loaded = true
                    activeAudioTrack = -1
                    if (seekable) position = live.startAt
                    syncPlayback()
                }
            }
            property Timer rewindStill: Timer {
                interval: Math.max(1, live.fade)
                running: movie.loaded && !movie.running && !live.automatic
                onTriggered: if (movie.seekable) movie.position = live.startAt
            }
            property Connections settingsChanges: Connections {
                target: live
                function onStartAtChanged() {
                    if (movie.loaded && !movie.running && !movie.holding && movie.seekable)
                        movie.position = live.startAt
                }
            }
            onRunningChanged: Qt.callLater(syncPlayback)
            onErrorOccurred: {
                loaded = false
                console.warn("Orbit wallpaper", errorString)
            }
        }
    }
    function reset() {
        generation++
        if (extract.running) extract.running=false
        settle.stop()
        preparing=false
        tail=false
    }
    function prepare() {
        if (locked && awake && (automatic || tailMs>0)) preparing=true
    }
    onLockedChanged: {
        if (locked) reset()
        else {
            if (awake && (automatic || tailMs>0)) {
                tail=true
                settle.restart()
            }
            preparing=false
        }
    }
    onAwakeChanged: if (!awake) reset()
    readonly property string clipId: clip?.url ?? ""
    onClipIdChanged: {
        reset()
        still=""
        resumeAt=-1
    }
    Timer {
        id: settle
        interval: Math.max(1,live.tailMs)
        onTriggered: {
            if (live.automatic && live.awake && !live.locked) live.freeze()
            live.tail=false
        }
    }
    FileView {
        path: (Quickshell.env("XDG_CONFIG_HOME") || Quickshell.env("HOME")+"/.config")+"/caelestia/orbit-live.json"
        watchChanges: true
        onFileChanged: reload()
        onLoaded: {
            try { live.options=JSON.parse(text()) }
            catch (e) { live.options=({}) }
        }
        onLoadFailed: live.options=({})
    }
}
