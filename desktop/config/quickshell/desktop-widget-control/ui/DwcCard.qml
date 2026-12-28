import QtQuick
import Quickshell
import "js/Layout.js" as Layout
import "js/Modules.js" as Modules

// One widget as it looks on the desktop: the card (background, shadow,
// outline) with the module's own QML loaded inside. It knows nothing about the
// store, so the library can draw live thumbnails with the same component.
Item {
    id: card

    property string wid: ""
    property string type: ""
    property string sizeKey: "M"
    property var cfg: ({})
    property var st: Modules.styleDefaults()
    property real cellPx: DwcStore.cell
    property bool preview: false

    readonly property var dims: Layout.preset(sizeKey)
    readonly property real inset: Math.max(2, Math.round(cellPx * 0.1))
    readonly property var module: Modules.byType(type)
    // the widget's own look, or the desktop's
    readonly property bool glassMode:DwcStore.materialLayout
    readonly property bool edgeArt:glassMode && type==="media"
    readonly property real inner:edgeArt?0:st.padding
    readonly property string family: glassMode ? "pixel" : card.st.family && card.st.family !== "auto" ? card.st.family : DwcStore.family

    readonly property bool pixel: ["pixel","glass","oled"].indexOf(family)>=0
    readonly property color accent: glassMode ? DwcTheme.materialAccent(type) : DwcTheme.resolve(st.shade||"primary")
    readonly property bool asleep: preview || DwcData.idle || !!DwcStore.sleeping[wid]
    readonly property bool motionOk: !asleep && st.motion!=="none" && !(DwcData.orbitSaving && st.eco!==false)
    readonly property bool lifted: motionOk && pointer.hovered && !DwcStore.editing
    readonly property int speed: Math.round(20000/Math.max(25,st.speedPct||100))
    readonly property real edgeRadius: {
        const limit=Math.min(bg.width,bg.height)/2
        if(DwcStore.expressive){
            if(edgeArt)return limit*.34
            if(type==="battery-power")return limit
            if(type==="weather")return limit*.66
            if(type==="pomodoro" || type==="ram-ring")return limit
            if(type==="clock-led")return limit*.62
            return Math.min(36,limit*.31)
        }
        if(glassMode){
            if(type==="battery-power" || type==="clock-serif")return limit
            if(edgeArt)return limit*.34
            if(type==="clock-analog")return limit*.98
            if(type==="ram-ring" || type==="pomodoro")return limit*.64
            return Math.min(42,limit*(sizeKey==="S" ? .42 : .36))
        }
        if(st.shape==="pill")return limit
        if(st.shape==="tile")return limit*.17
        if(st.shape==="arch")return limit*.31
        if(st.shape==="custom")return st.radius
        if(loader.item && loader.item.cardRadius>=0)return loader.item.cardRadius
        return pixel?Math.min(limit,st.radius+(family==="pixel"?limit*.12:family==="oled"?0:limit*.05)):st.radius
    }
    HoverHandler {id:pointer;enabled:!card.asleep && !DwcStore.editing}
    width: dims.w * cellPx
    height: dims.h * cellPx

    // Cheap drop shadow: two soft rectangles, no offscreen blur pass.
    Rectangle {
        visible: card.st.shadow && card.st.background
        x: bg.x - 1
        y: bg.y + 2
        width: bg.width + 2
        height: bg.height + 2
        radius: bg.radius + 1
        color: Qt.rgba(0, 0, 0, DwcTheme.dark ? 0.105 : 0.065)
    }
    Rectangle {
        visible: card.st.shadow && card.st.background
        x: bg.x - 4
        y: bg.y + 3
        width: bg.width + 8
        height: bg.height + 8
        radius: bg.radius + 4
        color: Qt.rgba(0, 0, 0, DwcTheme.dark ? 0.048 : 0.03)
    }

    Rectangle {
        id: bg
        x: card.inset
        y: card.inset
        width: card.width - card.inset * 2
        height: card.height - card.inset * 2
        radius: card.edgeRadius
        topRightRadius:DwcStore.expressive && (card.type==="cpu-graph" || card.type==="weather") ? radius*.38 : !card.glassMode && card.st.shape==="arch"?Math.min(width,height)*.44:radius
        bottomLeftRadius:topRightRadius
        Behavior on radius {enabled:card.motionOk; NumberAnimation{duration:card.speed;easing.type:Easing.OutCubic}}
        border.width:card.st.border?(card.st.stroke??1):0
        border.color:DwcTheme.alpha(card.accent,.58)
        // Orbit Frost. The compositor blurs the wallpaper below the card.
        readonly property color baseTone: DwcStore.expressive ?
            DwcTheme.mix(card.accent, DwcTheme.mix(DwcTheme.alt,DwcTheme.card,.81),
                card.type==="clock-led" || card.type==="weather" ? .18 : card.type==="pixel-classes" ? .035 : .087) :
            card.glassMode ?
            DwcTheme.mix(card.accent,DwcTheme.card,card.type==="battery-power" ? .24 : card.edgeArt ? .06 : DwcTheme.dark ? .145 : .11) :
            card.family==="oled" ? (DwcTheme.dark ? "#040406" : "#f7f5fa") :
            card.family==="pixel" ? DwcTheme.mix(card.accent,DwcTheme.card, DwcTheme.dark ? .22 : .16) :
            DwcTheme.mix(card.accent,
            DwcTheme.mix(DwcTheme.card, DwcTheme.dark ? "#20212c" : "#f6f7fb", 0.28),
            DwcTheme.dark ? 0.115 : 0.065)
        color: card.st.background ? DwcTheme.alpha(baseTone,
            DwcStore.expressive ? 1.0 : Math.pow(card.st.bgOpacity, DwcTheme.dark ? 1.85 : 1.36)) : "transparent"
        antialiasing: true
        Rectangle {
            anchors.fill: parent
            radius: bg.radius
            visible: card.st.background && !DwcStore.expressive
            opacity:card.glassMode ? card.st.bgOpacity*.55 : card.st.bgOpacity*(card.family==="oled"?0:card.family==="pixel" ? .32:1)
            gradient: Gradient {
                GradientStop { position: 0; color: "#21ffffff" }
                GradientStop { position: 0.38; color: "#05ffffff" }
                GradientStop { position: 1; color: DwcTheme.alpha(DwcTheme.acc, 0.055) }
            }
        }
        // A static bevel and fine grain. No timer or per-frame repaint.
        Canvas {
            anchors.fill: parent
            visible: card.st.background && !DwcStore.expressive
            opacity:card.glassMode ? card.st.bgOpacity*.48 : card.st.shape==="arch"||card.family==="oled"?0:Math.min(1,card.st.bgOpacity*2)*(card.family==="pixel" ? .42:1)
            property real corner: bg.radius
            property bool outlined: card.st.border
            property bool night: DwcTheme.dark
            onCornerChanged: requestPaint()
            onOutlinedChanged: requestPaint()
            onNightChanged: requestPaint()
            onWidthChanged: requestPaint()
            onHeightChanged: requestPaint()
            onPaint: {
                const c = getContext("2d"), w = width, h = height
                c.clearRect(0, 0, w, h)
                if (w < 6 || h < 6) return
                const d = outlined ? 0.95 : 0.65
                const r = Math.max(0, Math.min(corner, w/2, h/2) - d)
                c.save()
                c.beginPath()
                c.roundedRect(d, d, w-2*d, h-2*d, r, r)
                const g = c.createLinearGradient(0, 0, w, h)
                g.addColorStop(0, "rgba(255,255,255,0.76)")
                g.addColorStop(0.23, "rgba(255,255,255,0.27)")
                g.addColorStop(0.56, night ? "rgba(255,255,255,0.10)" : "rgba(40,40,65,0.18)")
                g.addColorStop(0.83, "rgba(255,255,255,0.21)")
                g.addColorStop(1, "rgba(255,255,255,0.58)")
                c.strokeStyle = g
                c.lineWidth = d*2
                c.stroke()
                c.clip()
                c.fillStyle = "rgba(255,255,255,0.042)"
                let seed = 123
                for (let i=0; i<w*h/40; ++i) {
                    seed = seed*16807 % 2147483647
                    const x = seed % w
                    seed = seed*16807 % 2147483647
                    c.fillRect(x, seed % h, 1, 1)
                }
                c.restore()
            }
        }
    }

    Rectangle {
        anchors.fill:bg;radius:bg.radius;topRightRadius:bg.topRightRadius;bottomLeftRadius:bg.bottomLeftRadius
        color:DwcTheme.alpha(card.accent,card.lifted ? .085:0)
        visible:card.st.background
        Behavior on color {enabled:card.motionOk;ColorAnimation{duration:card.speed}}
    }
    Loader {
        id: loader
        scale:!card.edgeArt && card.lifted && card.st.motion!=="quiet" ? 1.018 : 1
        Behavior on scale {enabled:card.motionOk;NumberAnimation{duration:card.speed;easing.type:card.st.motion==="spring"?Easing.OutBack:Easing.OutCubic}}
        x: bg.x + card.inner
        y: bg.y + card.inner
        width: bg.width - card.inner * 2
        height: bg.height - card.inner * 2
        source: card.module ? Qt.resolvedUrl(card.module.source) : ""
        clip: true

        onLoaded: {
            item.pixelStyle=Qt.binding(function(){return card.st})
            item.pixelType=Qt.binding(function(){return card.type})
            item.wid = card.wid;
            item.cfg = card.cfg;
            item.sizeKey = card.sizeKey;
            item.preview = card.preview;
            item.family = Qt.binding(function () { return card.family; });
        }
    }

    MouseArea {
        anchors.fill:bg
        enabled:!card.preview && !card.asleep && !DwcStore.editing && !!card.st.tap && card.st.tap!=="native"
        cursorShape:card.st.tap==="disabled"?Qt.ArrowCursor:Qt.PointingHandCursor
        onClicked:{
            const cmd=({files:["nautilus","--new-window"],monitor:["gnome-system-monitor"],terminal:["ptyxis","--new-window"]})[card.st.tap]
            if(card.st.tap==="editor")DwcStore.editing=true
            else if(cmd)Quickshell.execDetached(cmd)
        }
    }
    onCfgChanged: if (loader.item) loader.item.cfg = card.cfg
    onSizeKeyChanged: if (loader.item) loader.item.sizeKey = card.sizeKey
}
