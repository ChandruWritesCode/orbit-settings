pragma ComponentBehavior: Bound
import QtQuick
import QtMultimedia
import qs.services

Item {
    id: scene
    property bool lockView: false
    property string registered: ""
    property var movie: null
    readonly property string displayKey: "output:" + (Window.window?.screen?.name ?? "")
    function registerOutput() {
        if (registered === displayKey) return
        if (registered) OrbitLive.detach(registered, output)
        registered = displayKey
        movie = OrbitLive.attach(registered, output, lockView)
    }
    Component.onCompleted: registerOutput()
    onDisplayKeyChanged: if (registered) registerOutput()
    Component.onDestruction: if (registered) OrbitLive.detach(registered, output)
    property bool capturing: false
    property int blendMs: 0
    function finish() {
        if (!capturing) return
        watchdog.stop()
        capturing = false
        movie?.finishFreeze()
    }
    Timer { id: watchdog; interval: 5300; onTriggered: scene.finish() }
    Connections {
        target: OrbitLive
        function onGenerationChanged() {
            if (OrbitLive.locked || !OrbitLive.awake) scene.blendMs = 0
            scene.finish()
        }
        function onFreeze() {
            if (scene.lockView || !scene.visible || !scene.movie?.loaded) return
            scene.blendMs = OrbitLive.tailMs > 0 ? Math.max(0, OrbitLive.options.freezeFade ?? 1000) : 0
            scene.capturing = true
            watchdog.restart()
            OrbitLive.capture(scene.movie.freezePoint(scene.blendMs))
        }
        function onClipIdChanged() { output.ready = false; output.clearOutput() }
    }
    Image {
        anchors.fill: parent
        source: OrbitLive.poster
        asynchronous: scene.lockView || !OrbitLive.still
        retainWhileLoading: true
        cache: !OrbitLive.still
        fillMode: Image.PreserveAspectCrop
    }
    VideoOutput {
        id: output
        anchors.fill: parent
        property bool ready: false
        readonly property bool showVideo: OrbitLive.awake && ready && scene.movie?.loaded &&
            (scene.lockView ? OrbitLive.locked : (OrbitLive.preparing || OrbitLive.tail || scene.capturing))
        opacity: showVideo ? 1 : 0
        endOfStreamPolicy: VideoOutput.KeepLastFrame
        fillMode: VideoOutput.PreserveAspectCrop
        Behavior on opacity {
            NumberAnimation {
                duration: output.showVideo || !OrbitLive.awake || OrbitLive.locked ? 0 :
                          (OrbitLive.automatic ? scene.blendMs : OrbitLive.fade)
                easing.type: Easing.InOutSine
            }
        }
        Connections {
            target: output.videoSink
            function onVideoFrameChanged() {
                if (scene.movie?.hasVideo && scene.movie.videoOutput === output) output.ready = true
            }
        }
    }
}
